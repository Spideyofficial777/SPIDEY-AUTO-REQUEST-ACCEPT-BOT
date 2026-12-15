"""Per-group auto-deletion of bot guard alert messages (default 30m, live-editable).

Automatically deletes guard alert notices sent by account_risk, spam_fingerprint,
automation_guard, and username_guard after a configurable per-group delay.
Pending deletions are persisted in MongoDB so Render restarts never leave orphan alerts.

Commands (work in groups including anonymous admins, and in private chat):
* /alertclean                     - show status + live inline buttons
* /alertclean <time>              - e.g. 30s, 5m, 15m, 30m, 1h, 24h
* /alertclean on|off|status
Aliases: /autodeletealerts, /cleanalerts
"""
import asyncio
import logging
import re
from datetime import datetime, timedelta, timezone

from pyrogram import enums, filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import admin_required, is_admin

logger = logging.getLogger(__name__)

_MIN_SECONDS = 5
_MAX_SECONDS = 86400  # 24h
_DURATION_RE = re.compile(r"^(\d+)\s*([smhd]?)$", re.IGNORECASE)
_SCHEDULER_TASK = None


def parse_duration_seconds(raw):
    if not raw:
        return None
    m = _DURATION_RE.match(raw.strip())
    if not m:
        return None
    val = int(m.group(1))
    unit = (m.group(2) or "m").lower()
    mult = {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit]
    total = val * mult
    if total < _MIN_SECONDS or total > _MAX_SECONDS:
        return None
    return total


def format_duration(seconds):
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds}s"
    if seconds % 3600 == 0:
        return f"{seconds // 3600}h"
    if seconds % 60 == 0:
        return f"{seconds // 60}m"
    mins, secs = divmod(seconds, 60)
    if mins >= 60:
        hrs, mins = divmod(mins, 60)
        return f"{hrs}h {mins}m"
    return f"{mins}m {secs}s"


def build_alertclean_keyboard(chat_id, settings):
    enabled = settings.get("enabled", True)
    delay = settings.get("delay_seconds", 1800)

    def _btn(label, secs):
        mark = " ✅" if enabled and delay == secs else ""
        return InlineKeyboardButton(f"{label}{mark}", callback_data=f"acln:{chat_id}:{secs}")

    off_label = "ᴏꜰꜰ ✅" if not enabled else "ᴏꜰꜰ ❌"
    return InlineKeyboardMarkup([
        [_btn("1m", 60), _btn("5m", 300), _btn("15m", 900)],
        [_btn("30m", 1800), _btn("1h", 3600), InlineKeyboardButton(off_label, callback_data=f"acln:{chat_id}:off")],
    ])


def format_alertclean_status(settings):
    enabled = settings.get("enabled", True)
    delay = settings.get("delay_seconds", 1800)
    return (
        "<b>🧹 ᴀʟᴇʀᴛ ᴀᴜᴛᴏ-ᴅᴇʟᴇᴛᴇ sᴇᴛᴛɪɴɢs</b>\n\n"
        f'<b>sᴛᴀᴛᴜs:</b> {"ᴏɴ ✅" if enabled else "ᴏꜰꜰ ❌"}\n'
        f"<b>ᴅᴇʟᴇᴛᴇ ᴀꜰᴛᴇʀ:</b> <code>{format_duration(delay)}</code>\n\n"
        "<i>ᴛᴀᴘ ᴀ ʙᴜᴛᴛᴏɴ ʙᴇʟᴏᴡ ᴛᴏ ᴜᴘᴅᴀᴛᴇ ʟɪᴠᴇ, ᴏʀ ᴜsᴇ:</i>\n"
        "<code>/alertclean 5m|30m|1h|off</code>"
    )


async def _delete_after_short(client, chat_id, message_id, delay):
    await asyncio.sleep(delay)
    try:
        await client.delete_messages(chat_id, message_id)
    except Exception:
        pass
    try:
        await db.group_db.remove_pending_alert_delete(chat_id, message_id)
    except Exception:
        pass


async def schedule_alert_delete(client, message):
    if not message or not getattr(message, "chat", None):
        return
    chat_id = message.chat.id
    settings = await db.group_db.get_alert_cleanup_settings(chat_id)
    if not settings.get("enabled", True):
        return
    delay = int(settings.get("delay_seconds", 1800))
    if delay <= 0:
        return
    delete_at = datetime.now(timezone.utc) + timedelta(seconds=delay)
    try:
        await db.group_db.add_pending_alert_delete(chat_id, message.id, delete_at)
    except Exception:
        logger.debug("alert_cleanup: failed to persist pending delete", exc_info=True)
    if delay <= 90:
        asyncio.create_task(_delete_after_short(client, chat_id, message.id, delay))


async def send_guard_alert(client, chat_id, text, **kwargs):
    """Drop-in replacement for client.send_message for guard alerts with auto-delete."""
    msg = await client.send_message(chat_id, text, **kwargs)
    await schedule_alert_delete(client, msg)
    return msg


async def _cleanup_loop(client):
    while True:
        try:
            due = await db.group_db.pop_due_alert_deletes(datetime.now(timezone.utc))
            for item in due:
                try:
                    await client.delete_messages(item["chat_id"], item["message_id"])
                except Exception:
                    pass
        except Exception:
            logger.debug("alert_cleanup sweep error", exc_info=True)
        await asyncio.sleep(30)


def start_alert_cleanup_scheduler(client):
    global _SCHEDULER_TASK
    if _SCHEDULER_TASK is None or _SCHEDULER_TASK.done():
        _SCHEDULER_TASK = asyncio.create_task(_cleanup_loop(client))
    return _SCHEDULER_TASK


async def handle_alertclean_command(client, chat_id, args):
    if not args or args[0].lower() == "status":
        settings = await db.group_db.get_alert_cleanup_settings(chat_id)
        return format_alertclean_status(settings), build_alertclean_keyboard(chat_id, settings)

    sub = args[0].lower()
    if sub in ("on", "enable", "yes"):
        await db.group_db.set_alert_cleanup_settings(chat_id, enabled=True)
        settings = await db.group_db.get_alert_cleanup_settings(chat_id)
        return format_alertclean_status(settings), build_alertclean_keyboard(chat_id, settings)

    if sub in ("off", "disable", "no", "0"):
        await db.group_db.set_alert_cleanup_settings(chat_id, enabled=False)
        settings = await db.group_db.get_alert_cleanup_settings(chat_id)
        return format_alertclean_status(settings), build_alertclean_keyboard(chat_id, settings)

    secs = parse_duration_seconds(sub)
    if secs is None:
        return (
            "ᴜsᴀɢᴇ: <code>/alertclean 30s|5m|30m|1h|24h|on|off|status</code>\n"
            "(ʀᴀɴɢᴇ: <code>5s</code> – <code>24h</code>)",
            None,
        )

    await db.group_db.set_alert_cleanup_settings(chat_id, enabled=True, delay_seconds=secs)
    settings = await db.group_db.get_alert_cleanup_settings(chat_id)
    return format_alertclean_status(settings), build_alertclean_keyboard(chat_id, settings)


@app.on_message(filters.command(["alertclean", "autodeletealerts", "cleanalerts"]) & filters.group)
@admin_required
async def alertclean_cmd(client, message, actor_id):
    text, markup = await handle_alertclean_command(client, message.chat.id, message.command[1:])
    await message.reply(text, parse_mode=enums.ParseMode.HTML, reply_markup=markup)


@app.on_callback_query(filters.regex(r"^acln:(-?\d+):(\d+|off|on)$"))
async def alertclean_callback(client, query):
    chat_id = int(query.matches[0].group(1))
    val = query.matches[0].group(2)

    if not query.from_user or not await is_admin(client, chat_id, query.from_user.id):
        return await query.answer("Only group admins can update this setting.", show_alert=True)

    if val == "off":
        await db.group_db.set_alert_cleanup_settings(chat_id, enabled=False)
        toast = "Auto-delete turned OFF"
    elif val == "on":
        await db.group_db.set_alert_cleanup_settings(chat_id, enabled=True)
        toast = "Auto-delete turned ON"
    else:
        secs = int(val)
        await db.group_db.set_alert_cleanup_settings(chat_id, enabled=True, delay_seconds=secs)
        toast = f"Auto-delete set to {format_duration(secs)}"

    settings = await db.group_db.get_alert_cleanup_settings(chat_id)
    try:
        await query.message.edit_text(
            format_alertclean_status(settings),
            parse_mode=enums.ParseMode.HTML,
            reply_markup=build_alertclean_keyboard(chat_id, settings),
        )
    except Exception:
        pass
    await query.answer(f"✅ {toast}")
