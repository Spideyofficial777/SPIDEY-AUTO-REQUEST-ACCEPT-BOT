import re
import time
import logging
import functools
from datetime import datetime, timedelta, timezone
from html import escape
from pyrogram import enums
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

DURATION_RE = re.compile(r'^([1-9]\d*)(s|m|h|d|w)$', re.I)
BUTTON_RE = re.compile(r'\[([^\]]+)\]\(buttonurl\s*:\s*(https?://[^\)\s]+)\s*\)', re.I)
USERNAME_RE = re.compile(r'^@[A-Za-z][A-Za-z0-9_]{3,31}$')
REPEAT_RE = re.compile(r'\{repeat\s+([^\}]*)\}', re.I)
REPEAT_INTERVALS = {
    '30s': 30,
    '1m': 60,
    '5m': 300,
    '10m': 600,
    '30m': 1800,
    '1h': 3600,
    '2h': 7200,
    '6h': 21600,
    '12h': 43200,
    '1d': 86400,
    '7d': 604800,
}
_ANON_ADMIN_ID = 'ANON_ADMIN'
GROUP_ANONYMOUS_BOT_ID = 1087968824
_ANON_VERIFY_TTL = 300
_verified_anon_chats = {}
_PENDING_TTL = 300
_pending_anon_actions = {}

logger = logging.getLogger(__name__)


def resolve_actor(message):
    if message.sender_chat and message.chat and message.sender_chat.id == message.chat.id:
        return _ANON_ADMIN_ID
    if message.from_user:
        if message.from_user.id == GROUP_ANONYMOUS_BOT_ID:
            return _ANON_ADMIN_ID
        return message.from_user.id
    return None


def is_anon_verified(chat_id):
    expiry = _verified_anon_chats.get(chat_id)
    return bool(expiry and expiry > time.monotonic())


def cache_anon_verified(chat_id):
    _verified_anon_chats[chat_id] = time.monotonic() + _ANON_VERIFY_TTL


async def send_prove_admin(message):
    try:
        await message.reply(
            'ᴀɴᴏɴʏᴍᴏᴜs ᴀᴅᴍɪɴ ᴅᴇᴛᴇᴄᴛᴇᴅ.\n'
            'ᴛᴀᴘ ʙᴇʟᴏᴡ ᴛᴏ ᴘʀᴏᴠᴇ ʏᴏᴜ ᴀʀᴇ ᴀɴ ᴀᴅᴍɪɴ ᴀɴᴅ ʏᴏᴜʀ ᴄᴏᴍᴍᴀɴᴅ ᴡɪʟʟ ʀᴜɴ ᴀᴜᴛᴏᴍᴀᴛɪᴄᴀʟʟʏ.',
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton('ᴘʀᴏᴠᴇ ᴀᴅᴍɪɴ', callback_data=f'proveadmin:{message.chat.id}')
            ]])
        )
    except Exception:
        logger.exception('sᴇɴᴅ_ᴘʀᴏᴠᴇ_ᴀᴅᴍɪɴ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s', getattr(message.chat, 'id', None))


def _queue_pending_anon_action(chat_id, wrapper, message):
    _pending_anon_actions[chat_id] = {
        'handler': wrapper,
        'message': message,
        'expires': time.monotonic() + _PENDING_TTL,
    }


def pop_pending_anon_action(chat_id):
    pending = _pending_anon_actions.pop(chat_id, None)
    if not pending:
        return None
    if pending['expires'] < time.monotonic():
        logger.debug('ᴘᴇɴᴅɪɴɢ ᴀɴᴏɴ ᴀᴄᴛɪᴏɴ ᴇxᴘɪʀᴇᴅ ᴄʜᴀᴛ=%s', chat_id)
        return None
    return pending


def admin_required(handler):
    @functools.wraps(handler)
    async def wrapper(client, message):
        try:
            actor_id = resolve_actor(message)
            if actor_id == _ANON_ADMIN_ID:
                if is_anon_verified(message.chat.id):
                    return await handler(client, message, _ANON_ADMIN_ID)
                _queue_pending_anon_action(message.chat.id, wrapper, message)
                return await send_prove_admin(message)
            if actor_id is None:
                return None
            admin = await is_admin(client, message.chat.id, actor_id)
            if admin:
                return await handler(client, message, actor_id)
            return None
        except Exception:
            logger.exception(
                'ᴜɴʜᴀɴᴅʟᴇᴅ ᴇxᴄᴇᴘᴛɪᴏɴ ɪɴ ᴀᴅᴍɪɴ_ʀᴇǫᴜɪʀᴇᴅ ʜᴀɴᴅʟᴇʀ=%s ᴄʜᴀᴛ=%s',
                handler.__name__,
                getattr(getattr(message, 'chat', None), 'id', None),
            )
    return wrapper


async def resolve_admin_actor(client, message):
    actor_id = resolve_actor(message)
    if actor_id is None:
        return None
    if actor_id == _ANON_ADMIN_ID:
        await send_prove_admin(message)
        return None
    if await is_admin(client, message.chat.id, actor_id):
        return actor_id
    return None


def parse_duration(value):
    if not value:
        return None
    match = DURATION_RE.fullmatch(value.strip())
    if not match:
        return None
    number = int(match.group(1))
    return number * {'s': 1, 'm': 60, 'h': 3600, 'd': 86400, 'w': 604800}[match.group(2).lower()]


def until_date(seconds):
    return datetime.now(timezone.utc) + timedelta(seconds=seconds)


async def is_admin(client, chat_id, user_id):
    if not user_id:
        return False
    if user_id == _ANON_ADMIN_ID:
        return is_anon_verified(chat_id)
    try:
        member = await client.get_chat_member(chat_id, user_id)
        return member.status in (enums.ChatMemberStatus.ADMINISTRATOR, enums.ChatMemberStatus.OWNER)
    except Exception:
        logger.debug(
            'ɪs_ᴀᴅᴍɪɴ ʟᴏᴏᴋᴜᴘ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s',
            chat_id, user_id, exc_info=True,
        )
        return False


async def is_owner(client, chat_id, user_id):
    if not user_id:
        return False
    if user_id == _ANON_ADMIN_ID:
        return False
    try:
        return (await client.get_chat_member(chat_id, user_id)).status == enums.ChatMemberStatus.OWNER
    except Exception:
        logger.debug(
            'ɪs_ᴏᴡɴᴇʀ ʟᴏᴏᴋᴜᴘ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s',
            chat_id, user_id, exc_info=True,
        )
        return False


async def can_target(client, chat_id, actor_id, target_id):
    if actor_id == target_id:
        return (False, 'ʏᴏᴜ ᴄᴀɴɴᴏᴛ ᴜsᴇ ᴛʜɪs ᴀᴄᴛɪᴏɴ ᴏɴ ʏᴏᴜʀsᴇʟꜰ.')
    try:
        target_is_owner = await is_owner(client, chat_id, target_id)
    except Exception:
        target_is_owner = False
    if target_is_owner:
        return (False, 'ɢʀᴏᴜᴘ ᴏᴡɴᴇʀ ᴄᴀɴɴᴏᴛ ʙᴇ ᴛᴀʀɢᴇᴛᴇᴅ.')
    try:
        target_is_admin = await is_admin(client, chat_id, target_id)
    except Exception:
        target_is_admin = False
    if target_is_admin:
        actor_is_owner = (actor_id == _ANON_ADMIN_ID) or await is_owner(client, chat_id, actor_id)
        if not actor_is_owner:
            return (False, 'ᴏɴʟʏ ᴛʜᴇ ᴏᴡɴᴇʀ ᴄᴀɴ ᴛᴀʀɢᴇᴛ ᴀɴ ᴀᴅᴍɪɴ.')
    return (True, None)


def target_user(message):
    if message.reply_to_message and message.reply_to_message.from_user:
        return message.reply_to_message.from_user
    return None


def command_reason(message, duration_command=False):
    start = 2 if duration_command else 1
    return ' '.join(message.command[start:]).strip()


class _StubUser:
    def __init__(self, user_id, username=None, first_name=''):
        self.id = user_id
        self.username = username
        self.first_name = escape(first_name) if first_name else ''

    @property
    def mention(self):
        if self.first_name:
            return self.first_name
        if self.username:
            return f'@{escape(self.username)}'
        return f'<code>{self.id}</code>'


async def resolve_target(client, message):
    tokens = list(message.command[1:])
    reply = message.reply_to_message

    if reply is not None:
        user = getattr(reply, 'from_user', None)
        if user is None:
            try:
                fresh = await client.get_messages(message.chat.id, reply.id)
                user = getattr(fresh, 'from_user', None) if fresh else None
            except Exception:
                logger.debug(
                    'ʀᴇsᴏʟᴠᴇ_ᴛᴀʀɢᴇᴛ: ꜰʀᴇsʜ ꜰᴇᴛᴄʜ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴍsɢ=%s',
                    message.chat.id, reply.id, exc_info=True,
                )
                user = None
        if user is not None and getattr(user, 'id', None):
            return (user, tokens)

    if tokens:
        candidate = tokens[0]
        is_username = bool(USERNAME_RE.match(candidate))
        is_id = candidate.lstrip('-').isdigit()
        if is_username or is_id:
            try:
                user = await client.get_users(candidate if is_username else int(candidate))
                return (user, tokens[1:])
            except Exception:
                logger.debug(
                    'ʀᴇsᴏʟᴠᴇ_ᴛᴀʀɢᴇᴛ: ɢᴇᴛ_ᴜsᴇʀs ꜰᴀɪʟᴇᴅ ᴄᴀɴᴅɪᴅᴀᴛᴇ=%s', candidate, exc_info=True,
                )
                if is_id:
                    return (_StubUser(int(candidate)), tokens[1:])
                return (None, tokens)

    return (None, tokens)


def render_template(template, user, chat):
    values = {
        'mention': user.mention,
        'first': escape(getattr(user, 'first_name', '') or ''),
        'username': '@' + user.username if getattr(user, 'username', None) else '',
        'id': user.id,
        'chat': escape(getattr(chat, 'title', '') or ''),
        'members': getattr(chat, 'members_count', '') or '',
    }
    try:
        return template.format(**values)
    except (KeyError, ValueError):
        return template


def parse_buttons(text):
    if not text:
        return (text, None)
    rows = []
    for label, url in BUTTON_RE.findall(text):
        rows.append([InlineKeyboardButton(label.strip(), url=url.strip())])
    clean = BUTTON_RE.sub('', text)
    clean = re.sub(r'\n{3,}', '\n\n', clean).strip()
    return (clean, InlineKeyboardMarkup(rows) if rows else None)


def media_payload(message, text_override=None):
    data = {'text': text_override if text_override is not None else (message.text or message.caption or '')}
    for attr in ('sticker', 'photo', 'video', 'animation', 'document', 'audio', 'voice'):
        media = getattr(message, attr, None)
        if media:
            data['media_type'] = attr
            data['file_id'] = media.file_id
            break
    return data


async def send_payload(message, data):
    text, markup = parse_buttons(data.get('text') or '')
    media_type, file_id = data.get('media_type'), data.get('file_id')
    if media_type == 'sticker':
        return await message.reply_sticker(file_id)
    if media_type and file_id:
        method = getattr(message, f'reply_{media_type}', None)
        if method:
            kwargs = {'reply_markup': markup}
            if media_type not in ('voice',):
                kwargs['caption'] = text or None
            return await method(file_id, **kwargs)
    if text:
        return await message.reply_text(text, reply_markup=markup)


async def send_payload_to_chat(client, chat_id, data):
    text, markup = parse_buttons(data.get('text') or '')
    media_type, file_id = data.get('media_type'), data.get('file_id')
    if media_type == 'sticker':
        return await client.send_sticker(chat_id, file_id)
    if media_type and file_id:
        method = getattr(client, f'send_{media_type}', None)
        if method:
            kwargs = {'reply_markup': markup}
            if media_type not in ('voice',):
                kwargs['caption'] = text or None
            return await method(chat_id, file_id, **kwargs)
    if text:
        return await client.send_message(chat_id, text, reply_markup=markup)


def extract_repeat(text):
    """
    Detect a {repeat <interval>} tag inside note text, strip it out, and
    resolve the interval to seconds.

    Returns a tuple: (clean_text, raw_interval_or_None, seconds_or_None)
    - raw_interval is None if no {repeat ...} tag was present at all.
    - seconds is None if the tag was present but the interval is invalid.
    """
    if not text:
        return (text or '', None, None)
    match = REPEAT_RE.search(text)
    if not match:
        return (text, None, None)
    raw = match.group(1).strip().lower()
    seconds = REPEAT_INTERVALS.get(raw)
    clean = REPEAT_RE.sub('', text)
    clean = re.sub(r'\n{3,}', '\n\n', clean).strip()
    return (clean, raw, seconds)


def humanize_interval(seconds):
    if not seconds:
        return 'unknown'
    units = (
        (604800, 'week'),
        (86400, 'day'),
        (3600, 'hour'),
        (60, 'minute'),
        (1, 'second'),
    )
    for unit_seconds, label in units:
        if seconds % unit_seconds == 0 and seconds >= unit_seconds:
            count = seconds // unit_seconds
            return f"{count} {label}" + ('s' if count != 1 else '')
    return f"{seconds} seconds"


def _is_anonymous_admin(message):
    if message.sender_chat and message.chat and message.sender_chat.id == message.chat.id:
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
