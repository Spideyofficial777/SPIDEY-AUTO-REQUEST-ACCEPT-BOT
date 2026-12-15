import asyncio
import logging
from pyrogram import filters, enums
from Spidey.bot import SpideyBot as app
from .helpers import (
    is_admin, resolve_target, can_target, admin_required,
    cache_anon_verified, pop_pending_anon_action,
)

logger = logging.getLogger(__name__)


@app.on_callback_query(filters.regex(r'^proveadmin:'))
async def prove_admin_callback(client, query):
    if not query.from_user:
        return
    try:
        chat_id = int(query.data.split(':', 1)[1])
    except (IndexError, ValueError):
        return await query.answer('ɪɴᴠᴀʟɪᴅ ʀᴇǫᴜᴇsᴛ.', show_alert=True)

    try:
        admin_ok = await is_admin(client, chat_id, query.from_user.id)
    except Exception:
        logger.exception('ᴘʀᴏᴠᴇ_ᴀᴅᴍɪɴ: ɪs_ᴀᴅᴍɪɴ ʟᴏᴏᴋᴜᴘ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, query.from_user.id)
        return await query.answer('ᴠᴇʀɪꜰɪᴄᴀᴛɪᴏɴ ᴇʀʀᴏʀ. ᴛʀʏ ᴀɢᴀɪɴ.', show_alert=True)

    if not admin_ok:
        return await query.answer('ʏᴏᴜ ᴀʀᴇ ɴᴏᴛ ᴀɴ ᴀᴅᴍɪɴ ɪɴ ᴛʜɪs ɢʀᴏᴜᴘ.', show_alert=True)

    cache_anon_verified(chat_id)
    pending = pop_pending_anon_action(chat_id)

    try:
        await query.answer('✅ ᴠᴇʀɪꜰɪᴇᴅ. ʀᴜɴɴɪɴɢ ʏᴏᴜʀ ᴄᴏᴍᴍᴀɴᴅ…', show_alert=True)
    except Exception:
        logger.debug('ᴘʀᴏᴠᴇ_ᴀᴅᴍɪɴ: ǫᴜᴇʀʏ.ᴀɴsᴡᴇʀ ꜰᴀɪʟᴇᴅ', exc_info=True)

    msg = None
    try:
        msg = await query.message.edit_text('✅ ᴀᴅᴍɪɴ ᴠᴇʀɪꜰɪᴇᴅ. ʀᴜɴɴɪɴɢ ᴛʜᴇ ᴄᴏᴍᴍᴀɴᴅ…')
    except Exception:
        pass

    if pending:
        try:
            await pending['handler'](client, pending['message'])
        except Exception:
            logger.exception(
                'ᴘʀᴏᴠᴇ_ᴀᴅᴍɪɴ: ᴀᴜᴛᴏ-ᴇxᴇᴄᴜᴛᴇ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s', chat_id,
            )
        await asyncio.sleep(2)
        if msg is not None:
            try:
                await msg.delete()
            except Exception:
                pass
    else:
        logger.warning('ᴘʀᴏᴠᴇ_ᴀᴅᴍɪɴ: ɴᴏ ᴘᴇɴᴅɪɴɢ ᴀᴄᴛɪᴏɴ ꜰᴏᴜɴᴅ ᴄʜᴀᴛ=%s', chat_id)
        try:
            await query.message.edit_text('✅ ᴀᴅᴍɪɴ ᴠᴇʀɪꜰɪᴇᴅ. ʀᴇsᴇɴᴅ ʏᴏᴜʀ ᴄᴏᴍᴍᴀɴᴅ ɴᴏᴡ.')
        except Exception:
            pass


@app.on_message(filters.command('kick') & filters.group)
@admin_required
async def kick(client, message, actor_id):
    try:
        user, args = await resolve_target(client, message)
        if not user:
            return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')
        ok, error = await can_target(client, message.chat.id, actor_id, user.id)
        if not ok:
            return await message.reply(error)
        reason = ' '.join(args).strip()
        try:
            await client.ban_chat_member(message.chat.id, user.id)
            await client.unban_chat_member(message.chat.id, user.id)
        except Exception:
            logger.exception('ᴋɪᴄᴋ ᴀᴘɪ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', message.chat.id, user.id)
            return await message.reply('❌ ᴋɪᴄᴋ ꜰᴀɪʟᴇᴅ. ᴄʜᴇᴄᴋ ʙᴏᴛ ᴘᴇʀᴍɪssɪᴏɴs.')
        reason_line = f'\n<b>ʀᴇᴀsᴏɴ:</b> {reason}' if reason else ''
        await message.reply(
            f'👢 {user.mention} <b>ʜᴀs ʙᴇᴇɴ ᴋɪᴄᴋᴇᴅ.</b>{reason_line}',
            parse_mode=enums.ParseMode.HTML,
        )
    except Exception:
        logger.exception('ᴋɪᴄᴋ ʜᴀɴᴅʟᴇʀ ᴇʀʀᴏʀ ᴄʜᴀᴛ=%s', getattr(message.chat, 'id', None))
