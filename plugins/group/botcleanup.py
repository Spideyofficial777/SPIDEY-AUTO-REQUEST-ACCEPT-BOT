"""Remove other bots from groups, keeping only this bot.

* ``/removebots`` inside a group (group admins with ban rights): kicks every
  other bot from that group.
* ``/removeallbots confirm`` in private chat (``ADMINS`` only): does the same
  for every registered group. Without ``confirm`` it only shows a warning.
* ``/botlist`` inside a group (group admins): lists the bots in that group.
* ``/botlist`` in private chat (``ADMINS`` only): lists bots in every
  registered group.

This bot is never removed. A bot is removed by ban + unban, so it is kicked
but can be added back later.
"""
import asyncio
import logging

from pyrogram import enums, filters
from pyrogram.errors import FloodWait

from configs import ADMINS
from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import admin_required

logger = logging.getLogger(__name__)


async def _kick_one(client, chat_id, user_id):
    for attempt in range(2):
        try:
            await client.ban_chat_member(chat_id, user_id)
            await client.unban_chat_member(chat_id, user_id)
            return True
        except FloodWait as exc:
            await asyncio.sleep(exc.value)
        except Exception:
            logger.warning('could not remove bot %s from chat %s', user_id, chat_id, exc_info=True)
            return False
    return False


async def list_bots(client, chat_id):
    """Return [(label, user_id, is_this_bot)] for bots in the chat."""
    me = await client.get_me()
    result = []
    async for member in client.get_chat_members(chat_id, filter=enums.ChatMembersFilter.BOTS):
        user = member.user
        if not user:
            continue
        label = f'@{user.username}' if user.username else (user.first_name or str(user.id))
        result.append((label, user.id, user.id == me.id))
    return result


def _format_bots(bots):
    if not bots:
        return 'ɴᴏ ʙᴏᴛs ꜰᴏᴜɴᴅ.'
    lines = []
    for label, user_id, is_this in bots:
        suffix = ' (ᴛʜɪs ʙᴏᴛ)' if is_this else ''
        lines.append(f'• {label} <code>{user_id}</code>{suffix}')
    return '\n'.join(lines)


@app.on_message(filters.command('botlist') & filters.group)
@admin_required
async def botlist_here(client, message, actor_id):
    try:
        bots = await list_bots(client, message.chat.id)
    except Exception:
        logger.exception('botlist failed in chat %s', message.chat.id)
        return await message.reply('ᴄᴏᴜʟᴅ ɴᴏᴛ ʀᴇᴀᴅ ᴛʜᴇ ʙᴏᴛ ʟɪsᴛ. ᴄʜᴇᴄᴋ ᴍʏ ʀɪɢʜᴛs.')
    await message.reply(_format_bots(bots), parse_mode=enums.ParseMode.HTML)


@app.on_message(filters.command('botlist') & filters.private)
async def botlist_everywhere(client, message):
    if not message.from_user or message.from_user.id not in ADMINS:
        return
    groups = await db.list_registered_groups()
    chunks = []
    for item in groups:
        chat_id = item.get('id')
        if not chat_id:
            continue
        title = item.get('title') or str(chat_id)
        try:
            bots = await list_bots(client, chat_id)
            chunks.append(f'<b>{title}</b>\n' + _format_bots(bots))
        except Exception:
            chunks.append(f'<b>{title}</b>\nᴄᴀɴɴᴏᴛ ʀᴇᴀᴅ ʙᴏᴛ ʟɪsᴛ.')
    await message.reply('\n\n'.join(chunks) or 'ɴᴏ ɢʀᴏᴜᴘs ʀᴇɢɪsᴛᴇʀᴇᴅ.', parse_mode=enums.ParseMode.HTML)


async def remove_other_bots(client, chat_id):
    """Return (removed, failed) counts. Raises if the bot list cannot be read."""
    me = await client.get_me()
    bots = [
        member async for member in client.get_chat_members(
            chat_id, filter=enums.ChatMembersFilter.BOTS,
        )
    ]
    removed = failed = 0
    for member in bots:
        user = member.user
        if not user or user.id == me.id:
            continue
        if await _kick_one(client, chat_id, user.id):
            removed += 1
        else:
            failed += 1
    return removed, failed


@app.on_message(filters.command('removebots') & filters.group)
@admin_required
async def remove_bots_here(client, message, actor_id):
    notice = await message.reply('ʀᴇᴍᴏᴠɪɴɢ ᴏᴛʜᴇʀ ʙᴏᴛs...')
    try:
        removed, failed = await remove_other_bots(client, message.chat.id)
    except Exception:
        logger.exception('removebots failed in chat %s', message.chat.id)
        return await notice.edit_text('ᴄᴏᴜʟᴅ ɴᴏᴛ ʀᴇᴀᴅ ᴛʜᴇ ʙᴏᴛ ʟɪsᴛ. ᴄʜᴇᴄᴋ ᴍʏ ʀɪɢʜᴛs.')
    await notice.edit_text(f'ʀᴇᴍᴏᴠᴇᴅ {removed} ʙᴏᴛ(s). ꜰᴀɪʟᴇᴅ: {failed}.')


@app.on_message(filters.command('removeallbots') & filters.private)
async def remove_bots_everywhere(client, message):
    if not message.from_user or message.from_user.id not in ADMINS:
        return
    if 'confirm' not in message.command[1:]:
        return await message.reply(
            '⚠️ ᴛʜɪs ʀᴇᴍᴏᴠᴇs ᴇᴠᴇʀʏ ᴏᴛʜᴇʀ ʙᴏᴛ ɪɴ ᴇᴠᴇʀʏ ʀᴇɢɪsᴛᴇʀᴇᴅ ɢʀᴏᴜᴘ.\n'
            'ᴛʏᴘᴇ <code>/removeallbots confirm</code> ᴛᴏ ʀᴜɴ ɪᴛ.',
            parse_mode=enums.ParseMode.HTML,
        )
    groups = await db.list_registered_groups()
    total_removed = total_failed = skipped = 0
    for item in groups:
        chat_id = item.get('id')
        if not chat_id:
            continue
        try:
            removed, failed = await remove_other_bots(client, chat_id)
        except Exception:
            skipped += 1
            logger.warning('removeallbots skipped chat %s', chat_id, exc_info=True)
            continue
        total_removed += removed
        total_failed += failed
    await message.reply(
        f'ᴅᴏɴᴇ. ʀᴇᴍᴏᴠᴇᴅ: {total_removed}, ꜰᴀɪʟᴇᴅ: {total_failed}, '
        f'ɢʀᴏᴜᴘs sᴋɪᴘᴘᴇᴅ: {skipped}.'
    )
