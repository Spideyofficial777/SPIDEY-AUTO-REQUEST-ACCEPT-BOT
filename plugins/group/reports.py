import logging
from pyrogram import enums, filters
from pyrogram.types import ChatPermissions, InlineKeyboardButton, InlineKeyboardMarkup

from Spidey.bot import SpideyBot as app
from database.database import db
from .alert_cleanup import schedule_alert_delete
from .helpers import can_target, is_admin, until_date

logger = logging.getLogger(__name__)

_MUTE_SECONDS = 3600
_MUTE_PERMS = ChatPermissions()


def _build_report_keyboard(chat_id, msg_id, target_uid):
    if target_uid:
        return InlineKeyboardMarkup([
            [
                InlineKeyboardButton("🗑️ ᴅᴇʟᴇᴛᴇ", callback_data=f"rep:del:{chat_id}:{msg_id}:{target_uid}"),
                InlineKeyboardButton("🔇 ᴍᴜᴛᴇ 1ʜ", callback_data=f"rep:mute:{chat_id}:{msg_id}:{target_uid}"),
            ],
            [
                InlineKeyboardButton("🚫 ʙᴀɴ", callback_data=f"rep:ban:{chat_id}:{msg_id}:{target_uid}"),
                InlineKeyboardButton("❌ ᴅɪsᴍɪss", callback_data=f"rep:dismiss:{chat_id}:{msg_id}:{target_uid}"),
            ],
        ])
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🗑️ ᴅᴇʟᴇᴛᴇ", callback_data=f"rep:del:{chat_id}:{msg_id}:0"),
            InlineKeyboardButton("❌ ᴅɪsᴍɪss", callback_data=f"rep:dismiss:{chat_id}:{msg_id}:0"),
        ],
    ])


@app.on_message((filters.command("report") | filters.regex(r"(?i)(?:^|\s)@admins?(?:\s|$)")) & filters.group)
async def report(client, message):
    if not message.from_user or await is_admin(client, message.chat.id, message.from_user.id):
        return

    reply = message.reply_to_message
    if not reply:
        warn = await message.reply("ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴍᴇssᴀɢᴇ ᴛᴏ ʀᴇᴘᴏʀᴛ ɪᴛ ᴛᴏ ᴀᴅᴍɪɴs.")
        await schedule_alert_delete(client, warn)
        return

    target_user = reply.from_user
    target_uid = target_user.id if target_user else 0
    if target_uid:
        if target_user.is_self or await is_admin(client, message.chat.id, target_uid):
            warn = await message.reply("ᴀᴅᴍɪɴs ᴄᴀɴɴᴏᴛ ʙᴇ ʀᴇᴘᴏʀᴛᴇᴅ.")
            await schedule_alert_delete(client, warn)
            return

    mentions = []
    async for member in client.get_chat_members(message.chat.id, filter=enums.ChatMembersFilter.ADMINISTRATORS):
        if member.user and not member.user.is_bot:
            mentions.append(f'<a href="tg://user?id={member.user.id}">\u2064</a>')

    reason = ""
    if message.command and message.command[0].lower() == "report" and len(message.command) > 1:
        reason = " ".join(message.command[1:]).strip()[:200]

    target_label = target_user.mention if target_user else "<code>ᴄʜᴀɴɴᴇʟ / ᴀɴᴏɴʏᴍᴏᴜs</code>"
    lines = [
        "🚨 <b>ʀᴇᴘᴏʀᴛ ᴅᴇsᴋ</b>" + "".join(mentions),
        f"<b>ʀᴇᴘᴏʀᴛᴇʀ:</b> {message.from_user.mention}",
        f"<b>ᴛᴀʀɢᴇᴛ:</b> {target_label}",
    ]
    if reason:
        lines.append(f"<b>ʀᴇᴀsᴏɴ:</b> {reason}")
    lines.append("\n<i>ᴀᴅᴍɪɴs: ᴛᴀᴘ ᴀɴ ᴀᴄᴛɪᴏɴ ʙᴇʟᴏᴡ.</i>")

    markup = _build_report_keyboard(message.chat.id, reply.id, target_uid)
    await reply.reply("\n".join(lines), parse_mode=enums.ParseMode.HTML, reply_markup=markup)


@app.on_callback_query(filters.regex(r"^rep:(del|mute|ban|dismiss):(-?\d+):(\d+):(\d+)$"))
async def report_action_callback(client, query):
    action = query.matches[0].group(1)
    chat_id = int(query.matches[0].group(2))
    target_msg_id = int(query.matches[0].group(3))
    target_uid = int(query.matches[0].group(4))

    if not query.from_user or not await is_admin(client, chat_id, query.from_user.id):
        return await query.answer("Only group admins can handle reports.", show_alert=True)

    if action in ("mute", "ban"):
        if not target_uid:
            return await query.answer("Cannot punish this sender; use Delete instead.", show_alert=True)
        ok, err = await can_target(client, chat_id, query.from_user.id, target_uid)
        if not ok:
            return await query.answer(err or "Cannot target this user.", show_alert=True)

    label = "ᴅɪsᴍɪssᴇᴅ"
    try:
        if action == "del":
            try:
                await client.delete_messages(chat_id, target_msg_id)
            except Exception:
                pass
            label = "ᴍᴇssᴀɢᴇ ᴅᴇʟᴇᴛᴇᴅ 🗑️"
        elif action == "mute":
            try:
                await client.delete_messages(chat_id, target_msg_id)
            except Exception:
                pass
            await client.restrict_chat_member(
                chat_id, target_uid, _MUTE_PERMS, until_date=until_date(_MUTE_SECONDS),
            )
            await db.group_db.set_punishment(
                chat_id, target_uid, "mute", _MUTE_SECONDS, query.from_user.id, reason="report_action",
            )
            label = "ᴅᴇʟᴇᴛᴇᴅ & ᴍᴜᴛᴇᴅ 1ʜ 🔇"
        elif action == "ban":
            try:
                await client.delete_messages(chat_id, target_msg_id)
            except Exception:
                pass
            await client.ban_chat_member(chat_id, target_uid)
            await db.group_db.set_punishment(
                chat_id, target_uid, "ban", None, query.from_user.id, reason="report_action",
            )
            label = "ᴅᴇʟᴇᴛᴇᴅ & ʙᴀɴɴᴇᴅ 🚫"
    except Exception as exc:
        logger.debug("report action %s failed in %s: %s", action, chat_id, exc)
        return await query.answer("Action failed. Check bot admin rights.", show_alert=True)

    resolved_text = (
        f"✅ <b>ʀᴇᴘᴏʀᴛ ʀᴇsᴏʟᴠᴇᴅ</b>\n"
        f"<b>ᴀᴅᴍɪɴ:</b> {query.from_user.mention}\n"
        f"<b>ᴀᴄᴛɪᴏɴ:</b> {label}"
    )
    try:
        await query.message.edit_text(resolved_text, parse_mode=enums.ParseMode.HTML)
        await schedule_alert_delete(client, query.message)
    except Exception:
        pass
    await query.answer(f"Done: {action}")
