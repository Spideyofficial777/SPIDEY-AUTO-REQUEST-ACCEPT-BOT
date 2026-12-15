"""Adult-content guard with an escalating strike system.

Behaviour for non-admin members:

* A message whose text or caption contains an adult word is deleted.
* Offence 1 and 2: warning only ("warning 1/3", "warning 2/3").
* Offence 3: mute for MUTE_DURATIONS[0] (10 minutes).
* After a mute, every further offence gives one warning and an immediate mute,
  with a longer duration: 1 hour after the second mute, 1 day after the third.
* After MAX_MUTES mutes, the next offence bans the user.

Photos, static stickers and image files (JPEG, PNG, WebP, GIF, BMP up to 10 MB)
are also checked when GOOGLE_VISION_API_KEY is set (see imageguard.py).
Animated stickers, GIF animations and videos are not checked.

Admins, anonymous admins and the bot are exempt.

Commands:
* /adultword add|del <word>  (group admins) add or remove a group-specific word
* /adultwords                 show the words in use
* /strikes [reply|user]       (group admins) show a user's warnings and mutes
* /resetstrikes [reply|user]  (group admins) clear a user's warnings and mutes
"""
import asyncio
import logging
import os
import re

from pyrogram import enums, filters
from pyrogram.types import ChatPermissions

from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import admin_required, humanize_interval, resolve_target, until_date
from . import imageguard
from .linkguard import _is_exempt

logger = logging.getLogger(__name__)

WARN_LIMIT = 3
MUTE_DURATIONS = [600, 3600, 86400]   # mute 1: 10 min, mute 2: 1 h, mute 3: 1 day
MAX_MUTES = len(MUTE_DURATIONS)       # the offence after this many mutes is a ban
NOTICE_DELETE_AFTER = 20

WORDS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'adult', 'adult_words.txt')


def _load_words_file(path):
    try:
        with open(path, encoding='utf-8') as fh:
            lines = fh.read().splitlines()
    except OSError:
        logger.warning('adult words file not found: %s', path)
        return []
    words = []
    for line in lines:
        word = line.strip().lower()
        if word and not word.startswith('#'):
            words.append(word)
    return words


# Loaded once at startup from plugins/group/adult/adult_words.txt.
DEFAULT_ADULT_WORDS = _load_words_file(WORDS_FILE)

_ZERO_WIDTH = re.compile('[\u200b\u200c\u200d\u2060\ufeff\u00ad]')


def find_adult_word(text, words):
    if not text:
        return None
    clean = _ZERO_WIDTH.sub('', text)
    for word in words:
        if re.search(r'(?<!\w)' + re.escape(word) + r'(?!\w)', clean, re.IGNORECASE):
            return word
    return None


async def _words_for(chat_id):
    custom = await db.group_db.get_adult_words(chat_id)
    return sorted(set(DEFAULT_ADULT_WORDS) | set(custom))


async def _notice(client, chat_id, text):
    try:
        sent = await client.send_message(chat_id, text, parse_mode=enums.ParseMode.HTML)
    except Exception as exc:
        logger.warning('adult guard notice failed in chat %s: %s', chat_id, exc)
        return
    asyncio.create_task(_delete_later(sent, NOTICE_DELETE_AFTER))


async def _delete_later(message, delay):
    await asyncio.sleep(delay)
    try:
        await message.delete()
    except Exception:
        pass


async def _apply_offence(client, chat, user):
    state = await db.group_db.bump_adult_warning(chat.id, user.id, WARN_LIMIT)
    warns = state['warns']
    mutes = state.get('mutes', 0)
    next_at = state.get('next_mute_at', WARN_LIMIT)
    name = user.mention

    if mutes >= MAX_MUTES:
        try:
            await client.ban_chat_member(chat.id, user.id)
        except Exception:
            logger.warning('adult guard could not ban %s in %s', user.id, chat.id, exc_info=True)
            return
        await db.group_db.set_punishment(chat.id, user.id, 'ban', reason='adult content')
        return await _notice(client, chat.id, f'🚫 {name} ʙᴀɴɴᴇᴅ ꜰᴏʀ ᴀᴅᴜʟᴛ ᴄᴏɴᴛᴇɴᴛ ᴀғᴛᴇʀ {MAX_MUTES} ᴍᴜᴛᴇs.')

    if warns < next_at:
        return await _notice(
            client, chat.id,
            f'⚠️ {name} ᴡᴀʀɴɪɴɢ {warns}/{next_at}. ᴀᴅᴜʟᴛ ᴄᴏɴᴛᴇɴᴛ ɪs ɴᴏᴛ ᴀʟʟᴏᴡᴇᴅ.',
        )

    duration = MUTE_DURATIONS[min(mutes, MAX_MUTES - 1)]
    try:
        await client.restrict_chat_member(
            chat.id, user.id, ChatPermissions(), until_date=until_date(duration),
        )
    except Exception:
        logger.warning('adult guard could not mute %s in %s', user.id, chat.id, exc_info=True)
        return
    await db.group_db.record_adult_mute(chat.id, user.id, warns)
    await db.group_db.set_punishment(chat.id, user.id, 'mute', duration, reason='adult content')
    await _notice(
        client, chat.id,
        f'⚠️ {name} ᴡᴀʀɴɪɴɢ {warns}/{next_at}. 🔇 ᴍᴜᴛᴇᴅ ꜰᴏʀ {humanize_interval(duration)} '
        f'(ᴍᴜᴛᴇ {mutes + 1}/{MAX_MUTES}) ꜰᴏʀ ᴀᴅᴜʟᴛ ᴄᴏɴᴛᴇɴᴛ.',
    )


# Vision accepts images up to about 10 MB; larger files are skipped.
IMAGE_MAX_BYTES = 10 * 1024 * 1024
IMAGE_MIME_TYPES = ('image/jpeg', 'image/png', 'image/webp', 'image/gif', 'image/bmp')


def _image_candidate(message):
    """Return (file_unique_id, file_id) for a photo, static sticker or image file, else None."""
    photo = getattr(message, 'photo', None)
    if photo:
        return photo.file_unique_id, photo.file_id
    sticker = getattr(message, 'sticker', None)
    if sticker and not getattr(sticker, 'is_animated', False) and not getattr(sticker, 'is_video', False):
        return sticker.file_unique_id, sticker.file_id
    document = getattr(message, 'document', None)
    if document and (document.mime_type or '').lower() in IMAGE_MIME_TYPES:
        if (document.file_size or 0) <= IMAGE_MAX_BYTES:
            return document.file_unique_id, document.file_id
    return None


async def _image_is_adult(message, image):
    file_unique_id, _ = image
    try:
        buffer = await message.download(in_memory=True)
        data = buffer.getvalue()
    except Exception as exc:
        logger.warning('adult guard could not download image in chat %s: %s', message.chat.id, exc)
        return False
    return bool(await imageguard.classify_image(file_unique_id, data))


@app.on_message(filters.group, group=3)
@app.on_edited_message(filters.group, group=3)
async def enforce_adult_content(client, message):
    text = message.text or message.caption
    text_hit = False
    if text:
        words = await _words_for(message.chat.id)
        text_hit = find_adult_word(text, words) is not None
    image = None if text_hit else _image_candidate(message)
    if not text_hit and (image is None or not imageguard.is_enabled()):
        return
    if await _is_exempt(client, message):
        return
    if not text_hit and not await _image_is_adult(message, image):
        return
    try:
        await message.delete()
    except Exception as exc:
        logger.warning(
            'adult guard could not delete message %s in chat %s: %s',
            message.id, message.chat.id, exc,
        )
        return
    if message.from_user is None:
        return
    await _apply_offence(client, message.chat, message.from_user)


@app.on_message(filters.command('adultword') & filters.group)
@admin_required
async def adultword_cmd(client, message, actor_id):
    if len(message.command) < 3 or message.command[1].lower() not in ('add', 'del'):
        return await message.reply('ᴜsᴀɢᴇ: /adultword add <word> ᴏʀ /adultword del <word>')
    word = ' '.join(message.command[2:]).strip().lower()
    add = message.command[1].lower() == 'add'
    await db.group_db.set_adult_word(message.chat.id, word, add=add)
    await message.reply(f'ᴀᴅᴜʟᴛ ᴡᴏʀᴅ {"ᴀᴅᴅᴇᴅ" if add else "ʀᴇᴍᴏᴠᴇᴅ"}: {word}')


@app.on_message(filters.command('adultwords') & filters.group)
async def adultwords_cmd(client, message):
    words = await _words_for(message.chat.id)
    await message.reply('ᴀᴅᴜʟᴛ ᴡᴏʀᴅs:\n• ' + '\n• '.join(words))


@app.on_message(filters.command('strikes') & filters.group)
@admin_required
async def strikes_cmd(client, message, actor_id):
    user, _ = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')
    state = await db.group_db.get_adult_strikes(message.chat.id, user.id) or {}
    await message.reply(
        f'ᴡᴀʀɴɪɴɢs: {state.get("warns", 0)}\n'
        f'ᴍᴜᴛᴇs: {state.get("mutes", 0)}/{MAX_MUTES}\n'
        f'ɴᴇxᴛ ᴍᴜᴛᴇ ᴀᴛ ᴡᴀʀɴɪɴɢ: {state.get("next_mute_at", WARN_LIMIT)}'
    )


@app.on_message(filters.command('resetstrikes') & filters.group)
@admin_required
async def resetstrikes_cmd(client, message, actor_id):
    user, _ = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')
    await db.group_db.reset_adult_strikes(message.chat.id, user.id)
    await message.reply('ᴡᴀʀɴɪɴɢs ᴀɴᴅ ᴍᴜᴛᴇs ᴄʟᴇᴀʀᴇᴅ.')
