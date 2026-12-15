import io
import json
import logging
from datetime import datetime, timezone

from pyrogram import filters, enums
from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import admin_required

logger = logging.getLogger(__name__)

BACKUP_VERSION = 1


def _json_default(value):
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f'Object of type {type(value).__name__} is not JSON serializable')


def _parse_dt(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


@app.on_message(filters.command('backup') & filters.group)
@admin_required
async def backup_cmd(client, message, actor_id):

    chat_id = message.chat.id
    status = await message.reply('⏳ ʙᴜɪʟᴅɪɴɢ ʙᴀᴄᴋᴜᴘ...')

    try:
        notes = await db.group_db.list_notes_full(chat_id)
        filters_data = await db.group_db.list_filters_full(chat_id)
        locks = await db.group_db.get_locks(chat_id)
        locks.pop('_id', None)
        locks.pop('chat_id', None)
        blacklist = await db.group_db.get_blacklist(chat_id)
        settings = await db.get_settings(chat_id)

        payload = {
            'version': BACKUP_VERSION,
            'chat_id': chat_id,
            'chat_title': message.chat.title or str(chat_id),
            'exported_at': datetime.now(timezone.utc).isoformat(),
            'notes': notes,
            'filters': filters_data,
            'locks': locks,
            'blacklist': blacklist,
            'settings': settings,
        }

        raw = json.dumps(payload, default=_json_default, indent=2, ensure_ascii=False).encode('utf-8')
        buffer = io.BytesIO(raw)
        buffer.name = f'nexguard_backup_{chat_id}.json'

        await message.reply_document(
            buffer,
            caption=(
                f'✅ ʙᴀᴄᴋᴜᴘ ᴄᴏᴍᴘʟᴇᴛᴇ.\n'
                f'<b>ɴᴏᴛᴇs:</b> {len(notes)}  <b>ꜰɪʟᴛᴇʀs:</b> {len(filters_data)}  '
                f'<b>ʙʟᴀᴄᴋʟɪsᴛ:</b> {len(blacklist)}\n\n'
                f'ʀᴇᴘʟʏ ᴛᴏ ᴛʜɪs ꜰɪʟᴇ ᴡɪᴛʜ /restore ᴛᴏ ʀᴇsᴛᴏʀᴇ ɪᴛ.'
            ),
            parse_mode=enums.ParseMode.HTML,
        )
        await status.delete()
    except Exception:
        logger.exception('ʙᴀᴄᴋᴜᴘ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s', chat_id)
        await status.edit_text('❌ ʙᴀᴄᴋᴜᴘ ꜰᴀɪʟᴇᴅ. sᴇᴇ ʟᴏɢs ꜰᴏʀ ᴅᴇᴛᴀɪʟs.')


@app.on_message(filters.command('restore') & filters.group)
@admin_required
async def restore_cmd(client, message, actor_id):

    reply = message.reply_to_message
    if not reply or not reply.document:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ʙᴀᴄᴋᴜᴘ .json ꜰɪʟᴇ ᴡɪᴛʜ /restore.')
    if not (reply.document.file_name or '').lower().endswith('.json'):
        return await message.reply('ᴛʜᴀᴛ ᴅᴏᴇsɴ\'ᴛ ʟᴏᴏᴋ ʟɪᴋᴇ ᴀ ʙᴀᴄᴋᴜᴘ ꜰɪʟᴇ (.json ᴇxᴘᴇᴄᴛᴇᴅ).')
    if reply.document.file_size and reply.document.file_size > 5 * 1024 * 1024:
        return await message.reply('ʙᴀᴄᴋᴜᴘ ꜰɪʟᴇ ɪs ᴛᴏᴏ ʟᴀʀɢᴇ.')

    status = await message.reply('⏳ ʀᴇsᴛᴏʀɪɴɢ ʙᴀᴄᴋᴜᴘ...')

    try:
        buffer = await client.download_media(reply, in_memory=True)
        raw = bytes(buffer.getbuffer())
        payload = json.loads(raw.decode('utf-8'))
    except Exception:
        logger.exception('ʀᴇsᴛᴏʀᴇ: ᴅᴏᴡɴʟᴏᴀᴅ/ᴘᴀʀsᴇ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s', message.chat.id)
        return await status.edit_text('❌ ᴄᴏᴜʟᴅ ɴᴏᴛ ʀᴇᴀᴅ ᴛʜᴀᴛ ꜰɪʟᴇ. ɪs ɪᴛ ᴀ ᴠᴀʟɪᴅ ʙᴀᴄᴋᴜᴘ ᴇxᴘᴏʀᴛᴇᴅ ʙʏ /backup?')

    if not isinstance(payload, dict) or payload.get('version') != BACKUP_VERSION:
        return await status.edit_text('❌ ᴜɴʀᴇᴄᴏɢɴɪᴢᴇᴅ ᴏʀ ɪɴᴄᴏᴍᴘᴀᴛɪʙʟᴇ ʙᴀᴄᴋᴜᴘ ᴠᴇʀsɪᴏɴ.')

    chat_id = message.chat.id
    notes_restored = filters_restored = locks_restored = blacklist_restored = 0

    try:
        for note in payload.get('notes', []):
            key = note.get('key')
            if not key:
                continue
            await db.group_db.set_note(
                chat_id, key, note.get('data', {}),
                repeat_enabled=bool(note.get('repeat_enabled')),
                repeat_interval=note.get('repeat_interval'),
                next_run=_parse_dt(note.get('next_run')),
            )
            notes_restored += 1

        for flt in payload.get('filters', []):
            key = flt.get('key')
            if not key:
                continue
            await db.group_db.set_filter(chat_id, key, flt.get('data', {}))
            filters_restored += 1

        locks = payload.get('locks') or {}
        for key, value in locks.items():
            await db.group_db.set_lock(chat_id, key, bool(value))
            locks_restored += 1

        for word in payload.get('blacklist', []):
            await db.group_db.blacklist_word(chat_id, word, add=True)
            blacklist_restored += 1

        settings = payload.get('settings') or {}
        safe_settings = {k: v for k, v in settings.items() if k != '_id'}
        if safe_settings:
            await db.update_settings(chat_id, safe_settings)

        await status.edit_text(
            '✅ ʀᴇsᴛᴏʀᴇ ᴄᴏᴍᴘʟᴇᴛᴇ.\n\n'
            f'<b>ɴᴏᴛᴇs:</b> {notes_restored}\n'
            f'<b>ꜰɪʟᴛᴇʀs:</b> {filters_restored}\n'
            f'<b>ʟᴏᴄᴋs:</b> {locks_restored}\n'
            f'<b>ʙʟᴀᴄᴋʟɪsᴛ ᴡᴏʀᴅs:</b> {blacklist_restored}',
            parse_mode=enums.ParseMode.HTML,
        )
    except Exception:
        logger.exception('ʀᴇsᴛᴏʀᴇ: ᴀᴘᴘʟʏ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s', chat_id)
        await status.edit_text('⚠️ ʀᴇsᴛᴏʀᴇ ᴘᴀʀᴛɪᴀʟʟʏ ᴀᴘᴘʟɪᴇᴅ ʙᴇꜰᴏʀᴇ ᴀɴ ᴇʀʀᴏʀ ᴏᴄᴄᴜʀʀᴇᴅ. ᴄʜᴇᴄᴋ ʟᴏɢs.')
