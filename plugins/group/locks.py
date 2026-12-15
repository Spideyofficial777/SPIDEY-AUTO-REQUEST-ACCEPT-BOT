from pyrogram import filters
from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import admin_required, is_admin

TYPES = {'links', 'photo', 'video', 'sticker', 'gif', 'voice', 'audio', 'document', 'poll', 'forward', 'contact', 'location'}
# Links are blocked unless an admin unlocks them; link checks live in linkguard.py.
DEFAULT_LOCKED = {'links'}


def _is_locked(locks, key):
    return locks[key] if key in locks else key in DEFAULT_LOCKED


@app.on_message(filters.command(['lock', 'unlock']) & filters.group)
@admin_required
async def lock_cmd(client, message, actor_id):
    if len(message.command) < 2 or message.command[1].lower() not in TYPES:
        return await message.reply('ᴛʏᴘᴇs: ' + ', '.join(sorted(TYPES)))
    key = message.command[1].lower()
    await db.group_db.set_lock(message.chat.id, key, message.command[0].lower() == 'lock')
    await message.reply(f'{key} sᴇᴛᴛɪɴɢ ᴜᴘᴅᴀᴛᴇᴅ.')


@app.on_message(filters.command('locks') & filters.group)
async def lock_status(client, message):
    locks = await db.group_db.get_locks(message.chat.id)
    lines = [f'• {key}: {"ʟᴏᴄᴋᴇᴅ" if _is_locked(locks, key) else "ᴜɴʟᴏᴄᴋᴇᴅ"}' for key in sorted(TYPES)]
    await message.reply('ʟᴏᴄᴋ sᴛᴀᴛᴜs\n' + '\n'.join(lines))


@app.on_message(filters.group, group=5)
async def enforce(client, message):
    if not message.from_user:
        return
    if await is_admin(client, message.chat.id, message.from_user.id):
        return
    locks = await db.group_db.get_locks(message.chat.id)
    kind = None
    if message.photo: kind = 'photo'
    elif message.video: kind = 'video'
    elif message.sticker: kind = 'sticker'
    elif message.animation: kind = 'gif'
    elif message.voice: kind = 'voice'
    elif message.audio: kind = 'audio'
    elif message.document: kind = 'document'
    elif message.poll: kind = 'poll'
    elif getattr(message, 'forward_date', None): kind = 'forward'
    elif message.contact: kind = 'contact'
    elif message.location: kind = 'location'
    if kind and locks.get(kind):
        try:
            await message.delete()
        except Exception:
            pass
