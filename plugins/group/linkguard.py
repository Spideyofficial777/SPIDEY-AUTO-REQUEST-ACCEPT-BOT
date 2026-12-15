import asyncio
import logging
import re

from pyrogram import enums, filters
from pyrogram.types import InlineKeyboardMarkup

from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import GROUP_ANONYMOUS_BOT_ID, is_admin

logger = logging.getLogger(__name__)

NOTICE_DELETE_AFTER = 15
NOTICE_TEXT = "<b>sᴇɴᴅɪɴɢ ʟɪɴᴋ ɪs ɴᴏᴛ ᴀʟʟᴏᴡᴇᴅ ʜᴇʀᴇ ❌🤞🏻</b>"

_ZERO_WIDTH = re.compile('[​‌‍⁠﻿­]')

_TLDS = (
    'com|net|org|io|ly|gl|in|co|ai|app|dev|info|biz|xyz|online|site|link|'
    'live|top|pro|club|shop|store|tech|cc|gg|ru|tk|uk'
)

LINK_RE = re.compile(
    r'(?:https?://|ftp://|tg://|www\.)\S*'
    r'|(?<![@\w.\-/])telegram\.(?:me|dog)(?=[/\s]|$)\S*'
    r'|(?<![@\w.\-/])t\.me(?=[/\s]|$)\S*'
    r'|(?<![@\w.\-/])(?:[a-z0-9-]{1,63}\.)+(?:' + _TLDS + r')\b(?:/\S*)?',
    re.IGNORECASE,
)

_LINK_ENTITY_TYPES = (enums.MessageEntityType.URL, enums.MessageEntityType.TEXT_LINK)


def has_link_text(text):
    if not text:
        return False
    return bool(LINK_RE.search(_ZERO_WIDTH.sub('', text)))


def has_link_entity(entities):
    return any(getattr(entity, 'type', None) in _LINK_ENTITY_TYPES for entity in entities or [])


def has_link_button(markup):
    if not isinstance(markup, InlineKeyboardMarkup):
        return False
    return any(button.url for row in markup.inline_keyboard for button in row)


def message_has_link(message):
    return (
        has_link_text(message.text)
        or has_link_text(message.caption)
        or has_link_entity(message.entities)
        or has_link_entity(message.caption_entities)
        or has_link_button(message.reply_markup)
    )


def _is_anonymous_admin(message):
    if message.sender_chat and message.sender_chat.id == message.chat.id:
        return True
    return bool(message.from_user and message.from_user.id == GROUP_ANONYMOUS_BOT_ID)


async def _is_exempt(client, message):
    if _is_anonymous_admin(message):
        return True
    if message.from_user is None:
        return False
    if message.from_user.is_self:
        return True
    return await is_admin(client, message.chat.id, message.from_user.id)


async def _links_allowed(chat_id):
    locks = await db.group_db.get_locks(chat_id)
    return locks.get('links') is False


async def _delete_later(message, delay):
    await asyncio.sleep(delay)
    try:
        await message.delete()
    except Exception:
        pass


@app.on_message(filters.group, group=1)
@app.on_edited_message(filters.group, group=1)
async def enforce_link_guard(client, message):
    if not message_has_link(message):
        return
    if await _links_allowed(message.chat.id):
        return
    if await _is_exempt(client, message):
        return

    try:
        await message.delete()
    except Exception as exc:
        logger.warning(
            'link guard could not delete message %s in chat %s: %s',
            message.id, message.chat.id, exc,
        )
        return

    try:
        notice = await client.send_message(
            message.chat.id, NOTICE_TEXT, parse_mode=enums.ParseMode.HTML,
        )
    except Exception as exc:
        logger.warning('link guard notice failed in chat %s: %s', message.chat.id, exc)
        return
    asyncio.create_task(_delete_later(notice, NOTICE_DELETE_AFTER))
