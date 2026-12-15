"""Automation timing, join-to-message trap, and robotic cadence detection.

Catches userbot / automated spam accounts by detecting:
1. Join-to-Message Trap: posting within N seconds of joining the group.
2. Repeat Spam: sending the same normalized message N times within 60 seconds.
3. Robotic Cadence: sending >= 4 messages with near-constant inter-message
   intervals (low standard deviation, typical of sleep-loop automation).

Commands (work in groups including anonymous admins, and in private chat):
* /autoguard on|off
* /autoguard jointrap <0-300>        (seconds after join; 0 disables)
* /autoguard repeat <0-10>           (duplicate messages in 60s; 0 disables)
* /autoguard cadence on|off          (fixed-interval timing detector)
* /autoguard action ban|mute|shadowmute
* /autoguard status
"""
import logging
import math
import time
from collections import defaultdict, deque

from pyrogram import enums, filters
from pyrogram.types import ChatPermissions

from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import admin_required, until_date
from .helpers import _is_exempt
from .shadow_mute import apply_shadow_mute
from .alert_cleanup import send_guard_alert
from .spam_fingerprint import fingerprint_hash, normalize_spam_text

logger = logging.getLogger(__name__)

_VALID_ACTIONS = {'ban', 'mute', 'shadowmute'}
_MUTE_PERMS = ChatPermissions()

# Per-(chat_id, user_id) in-memory tracking
_join_times = {}
_msg_times = defaultdict(lambda: deque(maxlen=10))
_recent_hashes = defaultdict(lambda: deque(maxlen=15))


def _parse_int(value, minimum, maximum):
    try:
        num = int(value)
    except (TypeError, ValueError):
        return None
    if num < minimum or num > maximum:
        return None
    return num


def _is_robotic_cadence(timestamps):
    """Return True if >= 4 recent timestamps have near-identical intervals."""
    if len(timestamps) < 4:
        return False
    recent = list(timestamps)[-5:]
    intervals = [recent[i] - recent[i - 1] for i in range(1, len(recent))]
    avg = sum(intervals) / len(intervals)
    if avg <= 0 or avg > 60.0:
        return False
    variance = sum((x - avg) ** 2 for x in intervals) / len(intervals)
    stddev = math.sqrt(variance)
    # Robotic loop: very tight interval consistency (<= 0.6s stddev) or rapid burst (< 1.2s avg)
    return stddev <= 0.6 or (len(intervals) >= 4 and avg < 1.2)


async def _apply_auto_action(client, chat_id, user, action, reason, mute_seconds=3600):
    try:
        if action == 'ban':
            await client.ban_chat_member(chat_id, user.id)
            await db.group_db.set_punishment(chat_id, user.id, 'ban', reason=reason)
            return True
        if action == 'shadowmute':
            return await apply_shadow_mute(client, chat_id, user.id, reason=reason)
        await client.restrict_chat_member(
            chat_id, user.id, _MUTE_PERMS, until_date=until_date(mute_seconds),
        )
        await db.group_db.set_punishment(chat_id, user.id, 'mute', mute_seconds, reason=reason)
        return True
    except Exception:
        logger.debug('ᴀᴜᴛᴏɢᴜᴀʀᴅ: ᴀᴄᴛɪᴏɴ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user.id, exc_info=True)
        return False


async def handle_autoguard_command(client, chat_id, args):
    if not args:
        return (
            '<b>ᴀᴜᴛᴏᴍᴀᴛɪᴏɴ ɢᴜᴀʀᴅ ᴜsᴀɢᴇ</b>\n\n'
            '<code>/autoguard on|off</code>\n'
            '<code>/autoguard jointrap &lt;0-300&gt;</code> (sᴇᴄᴏɴᴅs)\n'
            '<code>/autoguard repeat &lt;0-10&gt;</code> (ᴅᴜᴘʟɪᴄᴀᴛᴇs ɪɴ 60s)\n'
            '<code>/autoguard cadence on|off</code>\n'
            '<code>/autoguard action ban|mute|shadowmute</code>\n'
            '<code>/autoguard status</code>'
        )

    sub = args[0].lower()

    if sub in ('on', 'off'):
        enabled = sub == 'on'
        await db.group_db.set_auto_guard_settings(chat_id, enabled=enabled)
        return f'✅ ᴀᴜᴛᴏᴍᴀᴛɪᴏɴ ɢᴜᴀʀᴅ {"ᴇɴᴀʙʟᴇᴅ" if enabled else "ᴅɪsᴀʙʟᴇᴅ"}.'

    if sub == 'jointrap':
        val = _parse_int(args[1] if len(args) > 1 else None, 0, 300)
        if val is None:
            return 'ᴜsᴀɢᴇ: <code>/autoguard jointrap 0-300</code>'
        await db.group_db.set_auto_guard_settings(chat_id, join_trap_seconds=val)
        return f'✅ ᴊᴏɪɴ-ᴛᴏ-ᴍᴇssᴀɢᴇ ᴛʀᴀᴘ sᴇᴛ ᴛᴏ <b>{val}s</b>.'

    if sub == 'repeat':
        val = _parse_int(args[1] if len(args) > 1 else None, 0, 10)
        if val is None:
            return 'ᴜsᴀɢᴇ: <code>/autoguard repeat 0-10</code>'
        await db.group_db.set_auto_guard_settings(chat_id, repeat_limit=val)
        return f'✅ ʀᴇᴘᴇᴀᴛ sᴘᴀᴍ ʟɪᴍɪᴛ sᴇᴛ ᴛᴏ <b>{val}</b>.'

    if sub == 'cadence':
        if len(args) < 2 or args[1].lower() not in ('on', 'off'):
            return 'ᴜsᴀɢᴇ: <code>/autoguard cadence on|off</code>'
        enabled = args[1].lower() == 'on'
        await db.group_db.set_auto_guard_settings(chat_id, cadence_enabled=enabled)
        return f'✅ ʀᴏʙᴏᴛɪᴄ ᴄᴀᴅᴇɴᴄᴇ ᴅᴇᴛᴇᴄᴛɪᴏɴ {"ᴇɴᴀʙʟᴇᴅ" if enabled else "ᴅɪsᴀʙʟᴇᴅ"}.'

    if sub == 'action':
        if len(args) < 2 or args[1].lower() not in _VALID_ACTIONS:
            return 'ᴜsᴀɢᴇ: <code>/autoguard action ban|mute|shadowmute</code>'
        act = args[1].lower()
        await db.group_db.set_auto_guard_settings(chat_id, action=act)
        return f'✅ ᴀᴜᴛᴏᴍᴀᴛɪᴏɴ ɢᴜᴀʀᴅ ᴀᴄᴛɪᴏɴ sᴇᴛ ᴛᴏ <b>{act}</b>.'

    if sub == 'status':
        s = await db.group_db.get_auto_guard_settings(chat_id)
        return (
            '<b>ᴀᴜᴛᴏᴍᴀᴛɪᴏɴ ɢᴜᴀʀᴅ sᴛᴀᴛᴜs</b>\n\n'
            f'<b>sᴛᴀᴛᴜs:</b> {"ᴏɴ" if s["enabled"] else "ᴏꜰꜰ"}\n'
            f'<b>ᴊᴏɪɴ ᴛʀᴀᴘ:</b> {s["join_trap_seconds"]}s\n'
            f'<b>ʀᴇᴘᴇᴀᴛ ʟɪᴍɪᴛ:</b> {s["repeat_limit"]} / 60s\n'
            f'<b>ᴄᴀᴅᴇɴᴄᴇ ᴅᴇᴛᴇᴄᴛ:</b> {"ᴏɴ" if s["cadence_enabled"] else "ᴏꜰꜰ"}\n'
            f'<b>ᴀᴄᴛɪᴏɴ:</b> {s["action"]}'
        )

    return 'ᴜɴᴋɴᴏᴡɴ ᴏᴘᴛɪᴏɴ. ᴜsᴇ <code>/autoguard</code> ᴛᴏ sᴇᴇ ᴜsᴀɢᴇ.'


@app.on_message(filters.command('autoguard') & filters.group)
@admin_required
async def autoguard_cmd(client, message, actor_id):
    result = await handle_autoguard_command(client, message.chat.id, message.command[1:])
    await message.reply(result, parse_mode=enums.ParseMode.HTML)


@app.on_message(filters.new_chat_members & filters.group, group=14)
async def track_join_time(client, message):
    now = time.monotonic()
    for user in message.new_chat_members:
        if getattr(user, 'is_self', False):
            continue
        _join_times[(message.chat.id, user.id)] = now


@app.on_message(filters.group, group=15)
async def enforce_automation_guard(client, message):
    if not message.from_user or message.new_chat_members or message.left_chat_member:
        return
    if await _is_exempt(client, message):
        return

    settings = await db.group_db.get_auto_guard_settings(message.chat.id)
    if not settings.get('enabled', False):
        return

    key = (message.chat.id, message.from_user.id)
    now = time.monotonic()
    trigger_reason = None

    # 1. Join-to-Message Trap
    join_trap = int(settings.get('join_trap_seconds', 20) or 0)
    joined_at = _join_times.get(key)
    if join_trap > 0 and joined_at is not None:
        elapsed = now - joined_at
        if elapsed <= join_trap:
            trigger_reason = f'join-to-message trap ({elapsed:.1f}s after join)'
        else:
            _join_times.pop(key, None)

    # 2. Repeat duplicate messages in 60s
    repeat_limit = int(settings.get('repeat_limit', 3) or 0)
    raw_text = message.text or message.caption or ''
    if not trigger_reason and repeat_limit >= 2 and raw_text:
        norm = normalize_spam_text(raw_text)
        if len(norm) >= 4:
            fp = fingerprint_hash(norm)
            hist = _recent_hashes[key]
            hist.append((now, fp))
            while hist and now - hist[0][0] > 60:
                hist.popleft()
            same_count = sum(1 for _, h in hist if h == fp)
            if same_count >= repeat_limit:
                trigger_reason = f'repeat spam ({same_count} identical messages in 60s)'

    # 3. Robotic fixed-interval cadence detection
    if not trigger_reason and settings.get('cadence_enabled', True):
        times = _msg_times[key]
        times.append(now)
        if _is_robotic_cadence(times):
            trigger_reason = 'robotic message cadence detected'

    if not trigger_reason:
        return

    _join_times.pop(key, None)
    _msg_times.pop(key, None)
    _recent_hashes.pop(key, None)

    try:
        await message.delete()
    except Exception:
        pass

    action = settings.get('action', 'ban')
    applied = await _apply_auto_action(
        client, message.chat.id, message.from_user, action, reason=trigger_reason,
    )
    if applied and action != 'shadowmute':
        try:
            await send_guard_alert(client, 
                message.chat.id,
                f'🤖 {message.from_user.mention} <b>{action}</b> ᴀᴘᴘʟɪᴇᴅ ({trigger_reason}).',
                parse_mode=enums.ParseMode.HTML,
            )
        except Exception:
            pass
