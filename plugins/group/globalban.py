import asyncio
import logging

from pyrogram import filters, enums
from pyrogram.types import ChatPermissions
from Spidey.bot import SpideyBot as app
from database.database import db
from configs import ADMINS
from .helpers import resolve_target

logger = logging.getLogger(__name__)

_FAN_OUT_DELAY = 0.35


def _is_bot_admin(user_id):
    return user_id in ADMINS


@app.on_message(filters.command('gban'))
async def gban(client, message):
    actor_id = message.from_user.id if message.from_user else None
    if not actor_id or not _is_bot_admin(actor_id):
        return

    user, args = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')
    if _is_bot_admin(user.id):
        return await message.reply('ʙᴏᴛ ᴀᴅᴍɪɴs ᴄᴀɴɴᴏᴛ ʙᴇ ɢʙᴀɴɴᴇᴅ.')

    reason = ' '.join(args).strip()
    await db.group_db.add_gban(user.id, actor_id, reason)

    groups = await db.list_registered_groups()
    banned, failed = 0, 0
    status = await message.reply(
        f'⏳ ɢʙᴀɴɴɪɴɢ {user.mention} ᴀᴄʀᴏss {len(groups)} ᴄʜᴀᴛs...', parse_mode=enums.ParseMode.HTML
    )
    for item in groups:
        chat_id = item.get('id')
        if not chat_id:
            continue
        try:
            await client.ban_chat_member(chat_id, user.id)
            banned += 1
        except Exception:
            failed += 1
            logger.debug('ɢʙᴀɴ: ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user.id, exc_info=True)
        await asyncio.sleep(_FAN_OUT_DELAY)

    reason_line = f'\n<b>ʀᴇᴀsᴏɴ:</b> {reason}' if reason else ''
    await status.edit_text(
        f'🌐🚫 {user.mention} ʜᴀs ʙᴇᴇɴ ɢʟᴏʙᴀʟʟʏ ʙᴀɴɴᴇᴅ.{reason_line}\n'
        f'<b>ʙᴀɴɴᴇᴅ ɪɴ:</b> {banned}/{len(groups)} ᴄʜᴀᴛs',
        parse_mode=enums.ParseMode.HTML,
    )


@app.on_message(filters.command('ungban'))
async def ungban(client, message):
    actor_id = message.from_user.id if message.from_user else None
    if not actor_id or not _is_bot_admin(actor_id):
        return

    user, _ = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')

    removed = await db.group_db.remove_gban(user.id)
    if not removed:
        return await message.reply('ᴛʜɪs ᴜsᴇʀ ɪs ɴᴏᴛ ɢʙᴀɴɴᴇᴅ.')

    groups = await db.list_registered_groups()
    unbanned = 0
    status = await message.reply(
        f'⏳ ᴜɴɢʙᴀɴɴɪɴɢ {user.mention} ᴀᴄʀᴏss {len(groups)} ᴄʜᴀᴛs...', parse_mode=enums.ParseMode.HTML
    )
    for item in groups:
        chat_id = item.get('id')
        if not chat_id:
            continue
        try:
            await client.unban_chat_member(chat_id, user.id)
            unbanned += 1
        except Exception:
            logger.debug('ᴜɴɢʙᴀɴ: ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user.id, exc_info=True)
        await asyncio.sleep(_FAN_OUT_DELAY)

    await status.edit_text(
        f'✅ {user.mention} ʜᴀs ʙᴇᴇɴ ᴜɴ-ɢʙᴀɴɴᴇᴅ.\n<b>ᴜɴʙᴀɴɴᴇᴅ ɪɴ:</b> {unbanned}/{len(groups)} ᴄʜᴀᴛs',
        parse_mode=enums.ParseMode.HTML,
    )


@app.on_message(filters.command('gmute'))
async def gmute(client, message):
    actor_id = message.from_user.id if message.from_user else None
    if not actor_id or not _is_bot_admin(actor_id):
        return

    user, args = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')
    if _is_bot_admin(user.id):
        return await message.reply('ʙᴏᴛ ᴀᴅᴍɪɴs ᴄᴀɴɴᴏᴛ ʙᴇ ɢᴍᴜᴛᴇᴅ.')

    reason = ' '.join(args).strip()
    await db.group_db.add_gmute(user.id, actor_id, reason)

    groups = await db.list_registered_groups()
    muted = 0
    status = await message.reply(
        f'⏳ ɢᴍᴜᴛɪɴɢ {user.mention} ᴀᴄʀᴏss {len(groups)} ᴄʜᴀᴛs...', parse_mode=enums.ParseMode.HTML
    )
    for item in groups:
        chat_id = item.get('id')
        if not chat_id:
            continue
        try:
            await client.restrict_chat_member(chat_id, user.id, ChatPermissions())
            muted += 1
        except Exception:
            logger.debug('ɢᴍᴜᴛᴇ: ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user.id, exc_info=True)
        await asyncio.sleep(_FAN_OUT_DELAY)

    reason_line = f'\n<b>ʀᴇᴀsᴏɴ:</b> {reason}' if reason else ''
    await status.edit_text(
        f'🌐🔇 {user.mention} ʜᴀs ʙᴇᴇɴ ɢʟᴏʙᴀʟʟʏ ᴍᴜᴛᴇᴅ.{reason_line}\n'
        f'<b>ᴍᴜᴛᴇᴅ ɪɴ:</b> {muted}/{len(groups)} ᴄʜᴀᴛs',
        parse_mode=enums.ParseMode.HTML,
    )


@app.on_message(filters.command('gunmute'))
async def gunmute(client, message):
    actor_id = message.from_user.id if message.from_user else None
    if not actor_id or not _is_bot_admin(actor_id):
        return

    user, _ = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')

    removed = await db.group_db.remove_gmute(user.id)
    if not removed:
        return await message.reply('ᴛʜɪs ᴜsᴇʀ ɪs ɴᴏᴛ ɢᴍᴜᴛᴇᴅ.')

    permissions = ChatPermissions(
        can_send_messages=True,
        can_add_web_page_previews=True,
        can_send_polls=True,
        can_invite_users=True,
    )
    groups = await db.list_registered_groups()
    unmuted = 0
    status = await message.reply(
        f'⏳ ᴜɴɢᴍᴜᴛɪɴɢ {user.mention} ᴀᴄʀᴏss {len(groups)} ᴄʜᴀᴛs...', parse_mode=enums.ParseMode.HTML
    )
    for item in groups:
        chat_id = item.get('id')
        if not chat_id:
            continue
        try:
            await client.restrict_chat_member(chat_id, user.id, permissions)
            unmuted += 1
        except Exception:
            logger.debug('ɢᴜɴᴍᴜᴛᴇ: ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user.id, exc_info=True)
        await asyncio.sleep(_FAN_OUT_DELAY)

    await status.edit_text(
        f'✅ {user.mention} ʜᴀs ʙᴇᴇɴ ᴜɴ-ɢᴍᴜᴛᴇᴅ.\n<b>ᴜɴᴍᴜᴛᴇᴅ ɪɴ:</b> {unmuted}/{len(groups)} ᴄʜᴀᴛs',
        parse_mode=enums.ParseMode.HTML,
    )


@app.on_message(filters.new_chat_members & filters.group, group=6)
async def gban_join_guard(client, message):
    for user in message.new_chat_members:
        try:
            if await db.group_db.is_gbanned(user.id):
                await client.ban_chat_member(message.chat.id, user.id)
                await message.reply(
                    f'🌐🚫 {user.mention} ɪs ɢʟᴏʙᴀʟʟʏ ʙᴀɴɴᴇᴅ ᴀɴᴅ ʜᴀs ʙᴇᴇɴ ʀᴇᴍᴏᴠᴇᴅ.',
                    parse_mode=enums.ParseMode.HTML,
                )
        except Exception:
            logger.debug(
                'ɢʙᴀɴ ᴊᴏɪɴ ɢᴜᴀʀᴅ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', message.chat.id, user.id, exc_info=True,
            )
