"""Filter and remove Telegram Deleted Accounts (zombies) from groups.

Commands (work in groups including anonymous admins, and in private chat):
* /deletedlist  (aliases: /deletedaccs, /zombies)
    Scans the group and lists/counts all deleted accounts.
* /removedeleted (aliases: /cleandeleted, /removezombies)
    Removes all non-admin deleted accounts from the group.
"""
import asyncio
import logging

from pyrogram import enums, filters
from pyrogram.errors import FloodWait

from Spidey.bot import SpideyBot as app
from .helpers import admin_required

logger = logging.getLogger(__name__)

_ADMIN_STATUSES = {
    enums.ChatMemberStatus.OWNER,
    enums.ChatMemberStatus.ADMINISTRATOR,
}
_KICK_DELAY = 0.15


async def _kick_deleted(client, chat_id, user_id):
    for _ in range(2):
        try:
            await client.ban_chat_member(chat_id, user_id)
            await client.unban_chat_member(chat_id, user_id)
            return True
        except FloodWait as exc:
            await asyncio.sleep(exc.value + 1)
        except Exception:
            logger.debug(
                'ᴅᴇʟᴇᴛᴇᴅ_ᴄʟᴇᴀɴᴜᴘ: ᴋɪᴄᴋ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s',
                chat_id, user_id, exc_info=True,
            )
            return False
    return False


async def scan_deleted_accounts(client, chat_id):
    """Return (deleted_members: list[int], deleted_admins: list[int])."""
    deleted_members = []
    deleted_admins = []
    async for member in client.get_chat_members(chat_id):
        user = getattr(member, 'user', None)
        if not user or not getattr(user, 'is_deleted', False):
            continue
        if member.status in _ADMIN_STATUSES:
            deleted_admins.append(user.id)
        else:
            deleted_members.append(user.id)
    return deleted_members, deleted_admins


async def handle_deleted_list(client, chat_id):
    try:
        members, admins = await scan_deleted_accounts(client, chat_id)
    except Exception:
        logger.exception('ᴅᴇʟᴇᴛᴇᴅʟɪsᴛ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s', chat_id)
        return '❌ ᴄᴏᴜʟᴅ ɴᴏᴛ sᴄᴀɴ ᴍᴇᴍʙᴇʀs. ᴄʜᴇᴄᴋ ʙᴏᴛ ᴀᴅᴍɪɴ ʀɪɢʜᴛs.'

    total = len(members) + len(admins)
    if total == 0:
        return '✅ ɴᴏ ᴅᴇʟᴇᴛᴇᴅ ᴀᴄᴄᴏᴜɴᴛs ꜰᴏᴜɴᴅ ɪɴ ᴛʜɪs ɢʀᴏᴜᴘ.'

    preview_ids = members[:30]
    lines = [f'• <code>{uid}</code>' for uid in preview_ids]
    extra = f'\n... ᴀɴᴅ {len(members) - 30} ᴍᴏʀᴇ.' if len(members) > 30 else ''
    admin_note = (
        f'\n<b>ᴅᴇʟᴇᴛᴇᴅ ᴀᴅᴍɪɴs (sᴋɪᴘᴘᴇᴅ ᴏɴ ʀᴇᴍᴏᴠᴇ):</b> {len(admins)}'
        if admins else ''
    )

    return (
        f'<b>👻 ᴅᴇʟᴇᴛᴇᴅ ᴀᴄᴄᴏᴜɴᴛs ꜰᴏᴜɴᴅ: {total}</b>\n'
        f'<b>ʀᴇᴍᴏᴠᴀʙʟᴇ ᴍᴇᴍʙᴇʀs:</b> {len(members)}{admin_note}\n\n'
        + ('\n'.join(lines) + extra if lines else '<i>ɴᴏ ʀᴇᴍᴏᴠᴀʙʟᴇ ɴᴏɴ-ᴀᴅᴍɪɴ ᴅᴇʟᴇᴛᴇᴅ ᴀᴄᴄᴏᴜɴᴛs.</i>')
        + '\n\nʀᴜɴ <code>/removedeleted</code> ᴛᴏ ʀᴇᴍᴏᴠᴇ ᴛʜᴇᴍ.'
    )


async def handle_remove_deleted(client, chat_id):
    try:
        members, admins = await scan_deleted_accounts(client, chat_id)
    except Exception:
        logger.exception('ʀᴇᴍᴏᴠᴇᴅᴇʟᴇᴛᴇᴅ sᴄᴀɴ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s', chat_id)
        return '❌ ᴄᴏᴜʟᴅ ɴᴏᴛ sᴄᴀɴ ᴍᴇᴍʙᴇʀs. ᴄʜᴇᴄᴋ ʙᴏᴛ ᴀᴅᴍɪɴ ʀɪɢʜᴛs.'

    if not members and not admins:
        return '✅ ɴᴏ ᴅᴇʟᴇᴛᴇᴅ ᴀᴄᴄᴏᴜɴᴛs ᴛᴏ ʀᴇᴍᴏᴠᴇ.'

    removed = 0
    failed = 0
    for uid in members:
        if await _kick_deleted(client, chat_id, uid):
            removed += 1
        else:
            failed += 1
        await asyncio.sleep(_KICK_DELAY)

    return (
        '<b>🧹 ᴅᴇʟᴇᴛᴇᴅ ᴀᴄᴄᴏᴜɴᴛ ᴄʟᴇᴀɴᴜᴘ ᴄᴏᴍᴘʟᴇᴛᴇ</b>\n\n'
        f'<b>ʀᴇᴍᴏᴠᴇᴅ:</b> {removed}\n'
        f'<b>ꜰᴀɪʟᴇᴅ:</b> {failed}\n'
        f'<b>sᴋɪᴘᴘᴇᴅ (ᴀᴅᴍɪɴs):</b> {len(admins)}'
    )


@app.on_message(filters.command(['deletedlist', 'deletedaccs', 'zombies']) & filters.group)
@admin_required
async def deleted_list_cmd(client, message, actor_id):
    status = await message.reply('🔍 sᴄᴀɴɴɪɴɢ ꜰᴏʀ ᴅᴇʟᴇᴛᴇᴅ ᴀᴄᴄᴏᴜɴᴛs...')
    result = await handle_deleted_list(client, message.chat.id)
    await status.edit_text(result, parse_mode=enums.ParseMode.HTML)


@app.on_message(filters.command(['removedeleted', 'cleandeleted', 'removezombies']) & filters.group)
@admin_required
async def remove_deleted_cmd(client, message, actor_id):
    status = await message.reply('🧹 sᴄᴀɴɴɪɴɢ & ʀᴇᴍᴏᴠɪɴɢ ᴅᴇʟᴇᴛᴇᴅ ᴀᴄᴄᴏᴜɴᴛs...')
    result = await handle_remove_deleted(client, message.chat.id)
    await status.edit_text(result, parse_mode=enums.ParseMode.HTML)
