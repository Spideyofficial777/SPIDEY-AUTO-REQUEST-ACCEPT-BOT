import asyncio
import logging
import secrets

from pyrogram import filters, enums
from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import admin_required, resolve_actor, resolve_target

logger = logging.getLogger(__name__)

# Small delay between cross-chat API calls when fanning an action out to every
# chat subscribed to a federation, to stay well clear of Telegram flood limits.
_FAN_OUT_DELAY = 0.35


def _new_fed_id():
    return secrets.token_hex(4)


async def _mention_or_id(client, user_id):
    try:
        user = await client.get_users(user_id)
        return user.mention
    except Exception:
        return f'<code>{user_id}</code>'


async def _resolve_fed_for_reply(message, fed_arg):
    """Resolve a fed_id either from an explicit argument or from the
    federation the current chat is subscribed to. Returns (fed_doc, error)."""
    fed_id = fed_arg
    if not fed_id:
        fed_id = await db.group_db.get_chat_fed(message.chat.id)
        if not fed_id:
            return None, 'ᴛʜɪs ᴄʜᴀᴛ ɪs ɴᴏᴛ sᴜʙsᴄʀɪʙᴇᴅ ᴛᴏ ᴀ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ. ɢɪᴠᴇ ᴀ ꜰᴇᴅ_ɪᴅ ᴏʀ ᴜsᴇ /joinfed.'
    fed = await db.group_db.get_fed(fed_id)
    if not fed:
        return None, 'ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ɴᴏᴛ ꜰᴏᴜɴᴅ.'
    return fed, None


@app.on_message(filters.command('newfed'))
async def new_fed(client, message):
    actor_id = resolve_actor(message)
    if not actor_id or actor_id == 'ANON_ADMIN':
        return await message.reply('ᴀɴᴏɴʏᴍᴏᴜs ᴀᴅᴍɪɴs ᴄᴀɴɴᴏᴛ ᴄʀᴇᴀᴛᴇ ꜰᴇᴅᴇʀᴀᴛɪᴏɴs. ᴅᴍ ᴛʜᴇ ʙᴏᴛ ɪɴsᴛᴇᴀᴅ.')
    if len(message.command) < 2:
        return await message.reply('ᴜsᴀɢᴇ: /newfed <name>')
    name = ' '.join(message.command[1:]).strip()[:64]
    fed_id = _new_fed_id()
    while await db.group_db.get_fed(fed_id):
        fed_id = _new_fed_id()
    await db.group_db.create_fed(fed_id, name, actor_id)
    await message.reply(
        f'✅ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ᴄʀᴇᴀᴛᴇᴅ.\n\n'
        f'<b>ɴᴀᴍᴇ:</b> {name}\n'
        f'<b>ꜰᴇᴅ ɪᴅ:</b> <code>{fed_id}</code>\n\n'
        f'ᴜsᴇ <code>/joinfed {fed_id}</code> ɪɴ ᴀ ɢʀᴏᴜᴘ ᴛᴏ sᴜʙsᴄʀɪʙᴇ ɪᴛ.',
        parse_mode=enums.ParseMode.HTML,
    )


@app.on_message(filters.command('delfed'))
async def del_fed(client, message):
    actor_id = resolve_actor(message)
    if not actor_id or actor_id == 'ANON_ADMIN':
        return
    if len(message.command) < 2:
        return await message.reply('ᴜsᴀɢᴇ: /delfed <fed_id>')
    fed_id = message.command[1].strip()
    fed = await db.group_db.get_fed(fed_id)
    if not fed:
        return await message.reply('ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ɴᴏᴛ ꜰᴏᴜɴᴅ.')
    if fed.get('owner_id') != actor_id:
        return await message.reply('ᴏɴʟʏ ᴛʜᴇ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ᴏᴡɴᴇʀ ᴄᴀɴ ᴅᴇʟᴇᴛᴇ ɪᴛ.')
    await db.group_db.delete_fed(fed_id)
    await message.reply('🗑 ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ᴅᴇʟᴇᴛᴇᴅ.')


@app.on_message(filters.command('joinfed') & filters.group)
@admin_required
async def join_fed(client, message, actor_id):
    if len(message.command) < 2:
        return await message.reply('ᴜsᴀɢᴇ: /joinfed <fed_id>')
    fed_id = message.command[1].strip()
    fed = await db.group_db.get_fed(fed_id)
    if not fed:
        return await message.reply('ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ɴᴏᴛ ꜰᴏᴜɴᴅ.')
    current = await db.group_db.get_chat_fed(message.chat.id)
    if current == fed_id:
        return await message.reply('ᴛʜɪs ᴄʜᴀᴛ ɪs ᴀʟʀᴇᴀᴅʏ sᴜʙsᴄʀɪʙᴇᴅ ᴛᴏ ᴛʜɪs ꜰᴇᴅᴇʀᴀᴛɪᴏɴ.')
    await db.group_db.join_fed(message.chat.id, fed_id)
    await message.reply(f'✅ ᴛʜɪs ᴄʜᴀᴛ ʜᴀs ᴊᴏɪɴᴇᴅ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ "{fed.get("name")}".')


@app.on_message(filters.command('leavefed') & filters.group)
@admin_required
async def leave_fed(client, message, actor_id):
    deleted = await db.group_db.leave_fed(message.chat.id)
    await message.reply('✅ ʟᴇꜰᴛ ᴛʜᴇ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ.' if deleted else 'ᴛʜɪs ᴄʜᴀᴛ ɪs ɴᴏᴛ sᴜʙsᴄʀɪʙᴇᴅ ᴛᴏ ᴀɴʏ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ.')


@app.on_message(filters.command('fpromote') & filters.group)
async def fpromote(client, message):
    actor_id = resolve_actor(message)
    if not actor_id:
        return
    fed_id = await db.group_db.get_chat_fed(message.chat.id)
    if not fed_id:
        return await message.reply('ᴛʜɪs ᴄʜᴀᴛ ɪs ɴᴏᴛ sᴜʙsᴄʀɪʙᴇᴅ ᴛᴏ ᴀ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ.')
    if not await db.group_db.is_fed_owner(fed_id, actor_id):
        return await message.reply('ᴏɴʟʏ ᴛʜᴇ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ᴏᴡɴᴇʀ ᴄᴀɴ ᴘʀᴏᴍᴏᴛᴇ ꜰᴇᴅ ᴀᴅᴍɪɴs.')
    user, _ = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')
    await db.group_db.add_fed_admin(fed_id, user.id)
    await message.reply(f'✅ {user.mention} ɪs ɴᴏᴡ ᴀ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ᴀᴅᴍɪɴ.', parse_mode=enums.ParseMode.HTML)


@app.on_message(filters.command('fdemote') & filters.group)
async def fdemote(client, message):
    actor_id = resolve_actor(message)
    if not actor_id:
        return
    fed_id = await db.group_db.get_chat_fed(message.chat.id)
    if not fed_id:
        return await message.reply('ᴛʜɪs ᴄʜᴀᴛ ɪs ɴᴏᴛ sᴜʙsᴄʀɪʙᴇᴅ ᴛᴏ ᴀ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ.')
    if not await db.group_db.is_fed_owner(fed_id, actor_id):
        return await message.reply('ᴏɴʟʏ ᴛʜᴇ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ᴏᴡɴᴇʀ ᴄᴀɴ ᴅᴇᴍᴏᴛᴇ ꜰᴇᴅ ᴀᴅᴍɪɴs.')
    user, _ = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')
    await db.group_db.remove_fed_admin(fed_id, user.id)
    await message.reply(f'✅ {user.mention} ɪs ɴᴏ ʟᴏɴɢᴇʀ ᴀ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ᴀᴅᴍɪɴ.', parse_mode=enums.ParseMode.HTML)


@app.on_message(filters.command('fban') & filters.group)
async def fban(client, message):
    actor_id = resolve_actor(message)
    if not actor_id:
        return
    fed_id = await db.group_db.get_chat_fed(message.chat.id)
    if not fed_id:
        return await message.reply('ᴛʜɪs ᴄʜᴀᴛ ɪs ɴᴏᴛ sᴜʙsᴄʀɪʙᴇᴅ ᴛᴏ ᴀ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ.')
    if not await db.group_db.is_fed_admin(fed_id, actor_id):
        return await message.reply('ᴏɴʟʏ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ᴀᴅᴍɪɴs ᴄᴀɴ ꜰʙᴀɴ.')

    user, args = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')
    if user.id == actor_id:
        return await message.reply('ʏᴏᴜ ᴄᴀɴɴᴏᴛ ꜰʙᴀɴ ʏᴏᴜʀsᴇʟꜰ.')
    if await db.group_db.is_fed_admin(fed_id, user.id):
        return await message.reply('ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ᴀᴅᴍɪɴs ᴄᴀɴɴᴏᴛ ʙᴇ ꜰʙᴀɴɴᴇᴅ.')

    reason = ' '.join(args).strip()
    await db.group_db.fed_ban_user(fed_id, user.id, actor_id, reason)

    chats = await db.group_db.list_fed_chats(fed_id)
    banned, failed = 0, 0
    status = await message.reply(f'⏳ ꜰʙᴀɴɴɪɴɢ {user.mention} ᴀᴄʀᴏss {len(chats)} ᴄʜᴀᴛs...', parse_mode=enums.ParseMode.HTML)
    for chat_id in chats:
        try:
            await client.ban_chat_member(chat_id, user.id)
            banned += 1
        except Exception:
            failed += 1
            logger.debug('ꜰʙᴀɴ: ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user.id, exc_info=True)
        await asyncio.sleep(_FAN_OUT_DELAY)

    reason_line = f'\n<b>ʀᴇᴀsᴏɴ:</b> {reason}' if reason else ''
    await status.edit_text(
        f'🚫 {user.mention} ʜᴀs ʙᴇᴇɴ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ-ʙᴀɴɴᴇᴅ.{reason_line}\n'
        f'<b>ʙᴀɴɴᴇᴅ ɪɴ:</b> {banned}/{len(chats)} ᴄʜᴀᴛs',
        parse_mode=enums.ParseMode.HTML,
    )


@app.on_message(filters.command('unfban') & filters.group)
async def unfban(client, message):
    actor_id = resolve_actor(message)
    if not actor_id:
        return
    fed_id = await db.group_db.get_chat_fed(message.chat.id)
    if not fed_id:
        return await message.reply('ᴛʜɪs ᴄʜᴀᴛ ɪs ɴᴏᴛ sᴜʙsᴄʀɪʙᴇᴅ ᴛᴏ ᴀ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ.')
    if not await db.group_db.is_fed_admin(fed_id, actor_id):
        return await message.reply('ᴏɴʟʏ ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ᴀᴅᴍɪɴs ᴄᴀɴ ᴜɴꜰʙᴀɴ.')

    user, _ = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')

    removed = await db.group_db.fed_unban_user(fed_id, user.id)
    if not removed:
        return await message.reply('ᴛʜɪs ᴜsᴇʀ ɪs ɴᴏᴛ ꜰᴇᴅ-ʙᴀɴɴᴇᴅ.')

    chats = await db.group_db.list_fed_chats(fed_id)
    unbanned = 0
    status = await message.reply(f'⏳ ᴜɴꜰʙᴀɴɴɪɴɢ {user.mention} ᴀᴄʀᴏss {len(chats)} ᴄʜᴀᴛs...', parse_mode=enums.ParseMode.HTML)
    for chat_id in chats:
        try:
            await client.unban_chat_member(chat_id, user.id)
            unbanned += 1
        except Exception:
            logger.debug('ᴜɴꜰʙᴀɴ: ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user.id, exc_info=True)
        await asyncio.sleep(_FAN_OUT_DELAY)

    await status.edit_text(
        f'✅ {user.mention} ʜᴀs ʙᴇᴇɴ ᴜɴ-ꜰʙᴀɴɴᴇᴅ.\n<b>ᴜɴʙᴀɴɴᴇᴅ ɪɴ:</b> {unbanned}/{len(chats)} ᴄʜᴀᴛs',
        parse_mode=enums.ParseMode.HTML,
    )


@app.on_message(filters.command('fadmins'))
async def fadmins(client, message):
    fed_arg = message.command[1].strip() if len(message.command) > 1 else None
    fed, error = await _resolve_fed_for_reply(message, fed_arg)
    if error:
        return await message.reply(error)

    owner_line = await _mention_or_id(client, fed.get('owner_id'))
    admin_lines = []
    for uid in fed.get('admins', []):
        admin_lines.append('• ' + await _mention_or_id(client, uid))

    text = f'<b>ꜰᴇᴅᴇʀᴀᴛɪᴏɴ:</b> {fed.get("name")}\n<b>ᴏᴡɴᴇʀ:</b> {owner_line}\n\n<b>ᴀᴅᴍɪɴs:</b>\n'
    text += '\n'.join(admin_lines) if admin_lines else 'ɴᴏɴᴇ'
    await message.reply(text, parse_mode=enums.ParseMode.HTML)


@app.on_message(filters.command('finfo'))
async def finfo(client, message):
    fed_arg = message.command[1].strip() if len(message.command) > 1 else None
    fed, error = await _resolve_fed_for_reply(message, fed_arg)
    if error:
        return await message.reply(error)

    owner_line = await _mention_or_id(client, fed.get('owner_id'))
    chat_count = await db.group_db.count_fed_chats(fed.get('fed_id'))
    ban_count = await db.group_db.count_fed_bans(fed.get('fed_id'))

    await message.reply(
        f'<b>ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ɪɴꜰᴏ</b>\n\n'
        f'<b>ɴᴀᴍᴇ:</b> {fed.get("name")}\n'
        f'<b>ꜰᴇᴅ ɪᴅ:</b> <code>{fed.get("fed_id")}</code>\n'
        f'<b>ᴏᴡɴᴇʀ:</b> {owner_line}\n'
        f'<b>ᴀᴅᴍɪɴs:</b> {len(fed.get("admins", []))}\n'
        f'<b>sᴜʙsᴄʀɪʙᴇᴅ ᴄʜᴀᴛs:</b> {chat_count}\n'
        f'<b>ʙᴀɴɴᴇᴅ ᴜsᴇʀs:</b> {ban_count}',
        parse_mode=enums.ParseMode.HTML,
    )


@app.on_message(filters.new_chat_members & filters.group, group=5)
async def fban_join_guard(client, message):
    fed_id = await db.group_db.get_chat_fed(message.chat.id)
    if not fed_id:
        return
    for user in message.new_chat_members:
        try:
            if await db.group_db.is_fed_banned(fed_id, user.id):
                await client.ban_chat_member(message.chat.id, user.id)
                await message.reply(
                    f'🚫 {user.mention} ɪs ꜰᴇᴅ-ʙᴀɴɴᴇᴅ ɪɴ ᴛʜɪs ꜰᴇᴅᴇʀᴀᴛɪᴏɴ ᴀɴᴅ ʜᴀs ʙᴇᴇɴ ʀᴇᴍᴏᴠᴇᴅ.',
                    parse_mode=enums.ParseMode.HTML,
                )
        except Exception:
            logger.debug(
                'ꜰʙᴀɴ ᴊᴏɪɴ ɢᴜᴀʀᴅ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', message.chat.id, user.id, exc_info=True,
            )
