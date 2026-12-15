"""Silent / Shadow-Mute trap for automated spammers.

Instead of publicly banning or warning a spammer (which alerts them to delete
and recreate their account), shadow-mute silently restricts them in the group
without posting any public notice. If a shadow-muted user somehow posts again
(e.g. after rejoining or permission changes), their message is quietly removed
and the silent mute is re-applied.

Commands (work in groups including anonymous admins, and in private chat):
* /shadowmute [reply|@username|user_id] [reason]   (alias: /smute)
* /unshadowmute [reply|@username|user_id]          (alias: /unsmute)
* /shadowmutes                                     (alias: /smutes)
"""
import asyncio
import logging

from pyrogram import enums, filters
from pyrogram.types import ChatPermissions

from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import admin_required, can_target, resolve_target, USERNAME_RE, _StubUser
from .helpers import _is_exempt

logger = logging.getLogger(__name__)

_MUTE_PERMS = ChatPermissions()
_UNMUTE_PERMS = ChatPermissions(
    can_send_messages=True,
    can_send_media_messages=True,
    can_add_web_page_previews=True,
)


async def apply_shadow_mute(client, chat_id, user_id, admin_id=None, reason=''):
    """Silently mute a user and persist them in the shadow-mute table."""
    await db.group_db.add_shadow_mute(chat_id, user_id, admin_id=admin_id, reason=reason)
    try:
        await client.restrict_chat_member(chat_id, user_id, _MUTE_PERMS)
    except Exception:
        logger.debug('sʜᴀᴅᴏᴡᴍᴜᴛᴇ: ʀᴇsᴛʀɪᴄᴛ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user_id, exc_info=True)
        return False
    try:
        await db.group_db.set_punishment(
            chat_id, user_id, 'shadowmute', admin_id=admin_id, reason=reason or 'shadowmute',
        )
    except Exception:
        pass
    return True


async def lift_shadow_mute(client, chat_id, user_id):
    """Remove a user from shadow-mute and restore chat permissions."""
    removed = await db.group_db.remove_shadow_mute(chat_id, user_id)
    try:
        chat = await client.get_chat(chat_id)
        perms = chat.permissions or _UNMUTE_PERMS
        await client.restrict_chat_member(chat_id, user_id, perms)
    except Exception:
        logger.debug('ᴜɴsʜᴀᴅᴏᴡᴍᴜᴛᴇ: ʀᴇsᴛᴏʀᴇ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user_id, exc_info=True)
    try:
        await db.group_db.clear_punishment(chat_id, user_id, 'shadowmute')
    except Exception:
        pass
    return bool(removed)


async def _resolve_user_from_args(client, args):
    if not args:
        return None, args
    candidate = args[0]
    is_username = bool(USERNAME_RE.match(candidate))
    is_id = candidate.lstrip('-').isdigit()
    if not (is_username or is_id):
        return None, args
    try:
        user = await client.get_users(candidate if is_username else int(candidate))
        return user, args[1:]
    except Exception:
        if is_id:
            return _StubUser(int(candidate)), args[1:]
        return None, args


async def handle_shadowmute_private(client, chat_id, command, args, actor_id):
    if command in ('shadowmutes', 'smutes'):
        items = await db.group_db.list_shadow_mutes(chat_id)
        if not items:
            return 'ɴᴏ sʜᴀᴅᴏᴡ-ᴍᴜᴛᴇᴅ ᴜsᴇʀs ɪɴ ᴛʜɪs ɢʀᴏᴜᴘ.'
        lines = [
            f'• <code>{item["user_id"]}</code>'
            + (f' — {item["reason"]}' if item.get('reason') else '')
            for item in items[:50]
        ]
        return '<b>sʜᴀᴅᴏᴡ-ᴍᴜᴛᴇᴅ ᴜsᴇʀs</b>\n\n' + '\n'.join(lines)

    user, rest = await _resolve_user_from_args(client, args)
    if not user:
        return f'ᴜsᴀɢᴇ: <code>/{command} &lt;@username|user_id&gt; [reason]</code>'

    if command in ('shadowmute', 'smute'):
        ok, error = await can_target(client, chat_id, actor_id, user.id)
        if not ok:
            return error
        reason = ' '.join(rest).strip()
        applied = await apply_shadow_mute(client, chat_id, user.id, admin_id=actor_id, reason=reason)
        if not applied:
            return '❌ ᴄᴏᴜʟᴅ ɴᴏᴛ sʜᴀᴅᴏᴡ-ᴍᴜᴛᴇ ᴛʜɪs ᴜsᴇʀ. ᴄʜᴇᴄᴋ ʙᴏᴛ ᴘᴇʀᴍɪssɪᴏɴs.'
        return f'🔇 {user.mention} sɪʟᴇɴᴛʟʏ ᴍᴜᴛᴇᴅ (sʜᴀᴅᴏᴡ-ᴍᴜᴛᴇ).'

    if command in ('unshadowmute', 'unsmute'):
        await lift_shadow_mute(client, chat_id, user.id)
        return f'🔊 {user.mention} ʀᴇᴍᴏᴠᴇᴅ ꜰʀᴏᴍ sʜᴀᴅᴏᴡ-ᴍᴜᴛᴇ.'

    return 'ᴜɴsᴜᴘᴘᴏʀᴛᴇᴅ ᴄᴏᴍᴍᴀɴᴅ.'


async def _delete_later(message, delay=5):
    await asyncio.sleep(delay)
    try:
        await message.delete()
    except Exception:
        pass


@app.on_message(filters.command(['shadowmute', 'smute']) & filters.group)
@admin_required
async def shadowmute_cmd(client, message, actor_id):
    user, args = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')
    ok, error = await can_target(client, message.chat.id, actor_id, user.id)
    if not ok:
        return await message.reply(error)

    reason = ' '.join(args).strip()
    applied = await apply_shadow_mute(client, message.chat.id, user.id, admin_id=actor_id, reason=reason)

    # Keep the group silent: remove the command message itself (and replied spam if any).
    try:
        await message.delete()
    except Exception:
        pass

    if not applied:
        notice = await client.send_message(
            message.chat.id,
            '❌ sʜᴀᴅᴏᴡ-ᴍᴜᴛᴇ ꜰᴀɪʟᴇᴅ. ᴄʜᴇᴄᴋ ʙᴏᴛ ʀᴇsᴛʀɪᴄᴛ ᴘᴇʀᴍɪssɪᴏɴs.',
        )
        asyncio.create_task(_delete_later(notice, 6))
        return

    # Notify admin privately if possible so nothing appears in the group chat.
    if isinstance(actor_id, int):
        try:
            await client.send_message(
                actor_id,
                f'🔇 <b>sʜᴀᴅᴏᴡ-ᴍᴜᴛᴇ ᴀᴘᴘʟɪᴇᴅ</b>\n'
                f'<b>ɢʀᴏᴜᴘ:</b> {message.chat.title}\n'
                f'<b>ᴜsᴇʀ:</b> {user.mention} (<code>{user.id}</code>)',
                parse_mode=enums.ParseMode.HTML,
            )
            return
        except Exception:
            pass


@app.on_message(filters.command(['unshadowmute', 'unsmute']) & filters.group)
@admin_required
async def unshadowmute_cmd(client, message, actor_id):
    user, _ = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')
    await lift_shadow_mute(client, message.chat.id, user.id)
    notice = await message.reply(
        f'🔊 {user.mention} <b>ʀᴇᴍᴏᴠᴇᴅ ꜰʀᴏᴍ sʜᴀᴅᴏᴡ-ᴍᴜᴛᴇ.</b>',
        parse_mode=enums.ParseMode.HTML,
    )
    asyncio.create_task(_delete_later(notice, 10))


@app.on_message(filters.command(['shadowmutes', 'smutes']) & filters.group)
@admin_required
async def shadowmutes_cmd(client, message, actor_id):
    text = await handle_shadowmute_private(client, message.chat.id, 'shadowmutes', [], actor_id)
    await message.reply(text, parse_mode=enums.ParseMode.HTML)


@app.on_message(filters.group, group=11)
async def enforce_shadow_mute(client, message):
    if not message.from_user:
        return
    if await _is_exempt(client, message):
        return
    if not await db.group_db.is_shadow_muted(message.chat.id, message.from_user.id):
        return
    # Silently re-apply mute and clean up stray message without notifying the user.
    try:
        await client.restrict_chat_member(message.chat.id, message.from_user.id, _MUTE_PERMS)
    except Exception:
        pass
    try:
        await message.delete()
    except Exception:
        pass
