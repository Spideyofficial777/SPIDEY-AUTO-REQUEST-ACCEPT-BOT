"""Per-group @username mention blocker (manual ON/OFF per group).

Blocks non-admin group messages (and edited messages) containing @username
mentions such as scam handles (@Yizuetn), while exempting group admins,
anonymous admins, @admin/@admins reports, the bot's own username, and any
per-group whitelisted usernames.

Commands (work in groups including anonymous admins, and in private chat):
* /usernameguard on|off
* /usernameguard action delete|mute|shadowmute|ban
* /usernameguard duration <1-10080>     (mute minutes when action is mute)
* /usernameguard allow <@username>      (whitelist a handle in this group)
* /usernameguard disallow <@username>   (remove from whitelist)
* /usernameguard clearallow             (clear whitelist)
* /usernameguard status
Aliases: /nousername, /blockusername
"""
import asyncio
import logging
import re

from pyrogram import enums, filters
from pyrogram.types import ChatPermissions

from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import admin_required, until_date
from .helpers import _is_exempt
from .shadow_mute import apply_shadow_mute
from .alert_cleanup import send_guard_alert

logger = logging.getLogger(__name__)

_VALID_ACTIONS = {'delete', 'mute', 'shadowmute', 'ban'}
_MUTE_PERMS = ChatPermissions()
_NOTICE_DELETE_AFTER = 12
_ALWAYS_EXEMPT = {'admin', 'admins'}

_ZERO_WIDTH = re.compile('[\u200b\u200c\u200d\u2060\ufeff\u00ad]')
_MENTION_RE = re.compile(r'(?<![A-Za-z0-9._%+-])@([A-Za-z][A-Za-z0-9_]{3,31})\b')
_CLEAN_HANDLE_RE = re.compile(r'^[A-Za-z][A-Za-z0-9_]{3,31}$')


def _parse_int(value, minimum, maximum):
    try:
        num = int(value)
    except (TypeError, ValueError):
        return None
    if num < minimum or num > maximum:
        return None
    return num


def _normalize_handle(raw):
    if not raw:
        return None
    handle = raw.strip().lstrip('@').lower()
    if not _CLEAN_HANDLE_RE.match(handle):
        return None
    return handle


def _extract_mentions_from_text(text):
    if not text:
        return set()
    cleaned = _ZERO_WIDTH.sub('', text)
    return {m.group(1).lower() for m in _MENTION_RE.finditer(cleaned)}


def _has_mention_entity(entities):
    return any(
        getattr(entity, 'type', None) == enums.MessageEntityType.MENTION
        for entity in (entities or [])
    )


def extract_message_mentions(message):
    """Return (mentions_set, has_mention_entity) for a Telegram message."""
    mentions = set()
    mentions |= _extract_mentions_from_text(getattr(message, 'text', None))
    mentions |= _extract_mentions_from_text(getattr(message, 'caption', None))
    has_entity = (
        _has_mention_entity(getattr(message, 'entities', None))
        or _has_mention_entity(getattr(message, 'caption_entities', None))
    )
    return mentions, has_entity


def _bot_username(client):
    raw = getattr(client, 'username', None) or ''
    return raw.strip().lstrip('@').lower()


def has_disallowed_username(message, client=None, whitelist=None):
    """Return True if the message contains any non-exempt @username mention."""
    mentions, has_entity = extract_message_mentions(message)
    if not mentions and not has_entity:
        return False

    allowed = set(_ALWAYS_EXEMPT)
    bot_uname = _bot_username(client)
    if bot_uname:
        allowed.add(bot_uname)
    if whitelist:
        allowed.update(w.strip().lstrip('@').lower() for w in whitelist if w)

    if mentions:
        return any(handle not in allowed for handle in mentions)
    # Entity reported a mention that regex didn't extract (e.g. unusual form)
    return True


async def _delete_later(message, delay=_NOTICE_DELETE_AFTER):
    await asyncio.sleep(delay)
    try:
        await message.delete()
    except Exception:
        pass


async def _apply_action(client, chat_id, user, action, mute_minutes=60):
    if action == 'delete' or user is None:
        return True
    try:
        if action == 'ban':
            await client.ban_chat_member(chat_id, user.id)
            await db.group_db.set_punishment(chat_id, user.id, 'ban', reason='username_guard')
            return True
        if action == 'shadowmute':
            return await apply_shadow_mute(client, chat_id, user.id, reason='username_guard')
        mute_seconds = max(60, int(mute_minutes) * 60)
        await client.restrict_chat_member(
            chat_id, user.id, _MUTE_PERMS, until_date=until_date(mute_seconds),
        )
        await db.group_db.set_punishment(
            chat_id, user.id, 'mute', mute_seconds, reason='username_guard',
        )
        return True
    except Exception:
        logger.debug('ᴜsᴇʀɴᴀᴍᴇ_ɢᴜᴀʀᴅ: ᴀᴄᴛɪᴏɴ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user.id, exc_info=True)
        return False


def _format_status(settings):
    whitelist = settings.get('whitelist') or []
    wl_text = ', '.join(f'@{u}' for u in whitelist) if whitelist else 'ɴᴏɴᴇ'
    return (
        '<b>@ᴜsᴇʀɴᴀᴍᴇ ɢᴜᴀʀᴅ sᴛᴀᴛᴜs</b>\n\n'
        f'<b>ᴇɴᴀʙʟᴇᴅ:</b> {"ᴏɴ ✅" if settings.get("enabled") else "ᴏꜰꜰ ❌"}\n'
        f'<b>ᴀᴄᴛɪᴏɴ:</b> <code>{settings.get("action", "delete")}</code>\n'
        f'<b>ᴍᴜᴛᴇ ᴅᴜʀᴀᴛɪᴏɴ:</b> <code>{settings.get("mute_minutes", 60)}m</code>\n'
        f'<b>ᴀʟʟᴏᴡᴇᴅ:</b> {wl_text}'
    )


async def handle_usernameguard_command(client, chat_id, args):
    if not args:
        settings = await db.group_db.get_username_guard_settings(chat_id)
        return (
            f'{_format_status(settings)}\n\n'
            '<b>ᴜsᴀɢᴇ:</b>\n'
            '<code>/usernameguard on|off</code>\n'
            '<code>/usernameguard action delete|mute|shadowmute|ban</code>\n'
            '<code>/usernameguard duration &lt;1-10080&gt;</code> (ᴍɪɴᴜᴛᴇs)\n'
            '<code>/usernameguard allow &lt;@username&gt;</code>\n'
            '<code>/usernameguard disallow &lt;@username&gt;</code>\n'
            '<code>/usernameguard clearallow</code>\n'
            '<code>/usernameguard status</code>'
        )

    sub = args[0].lower()

    if sub in ('on', 'enable', 'yes', '1'):
        await db.group_db.set_username_guard_settings(chat_id, enabled=True)
        return '✅ <b>@ᴜsᴇʀɴᴀᴍᴇ ɢᴜᴀʀᴅ ᴇɴᴀʙʟᴇᴅ</b> ꜰᴏʀ ᴛʜɪs ɢʀᴏᴜᴘ.\nɴᴏɴ-ᴀᴅᴍɪɴ @ᴜsᴇʀɴᴀᴍᴇ ᴍᴇɴᴛɪᴏɴs ᴡɪʟʟ ʙᴇ ʙʟᴏᴄᴋᴇᴅ.'

    if sub in ('off', 'disable', 'no', '0'):
        await db.group_db.set_username_guard_settings(chat_id, enabled=False)
        return '❌ <b>@ᴜsᴇʀɴᴀᴍᴇ ɢᴜᴀʀᴅ ᴅɪsᴀʙʟᴇᴅ</b> ꜰᴏʀ ᴛʜɪs ɢʀᴏᴜᴘ.'

    if sub == 'status':
        settings = await db.group_db.get_username_guard_settings(chat_id)
        return _format_status(settings)

    if sub == 'action':
        if len(args) < 2 or args[1].lower() not in _VALID_ACTIONS:
            return 'ᴜsᴀɢᴇ: <code>/usernameguard action delete|mute|shadowmute|ban</code>'
        act = args[1].lower()
        await db.group_db.set_username_guard_settings(chat_id, action=act)
        return f'✅ <b>@ᴜsᴇʀɴᴀᴍᴇ ɢᴜᴀʀᴅ ᴀᴄᴛɪᴏɴ</b> sᴇᴛ ᴛᴏ <code>{act}</code>.'

    if sub == 'duration':
        if len(args) < 2:
            return 'ᴜsᴀɢᴇ: <code>/usernameguard duration &lt;1-10080&gt;</code> (ᴍɪɴᴜᴛᴇs)'
        mins = _parse_int(args[1], 1, 10080)
        if mins is None:
            return 'ᴅᴜʀᴀᴛɪᴏɴ ᴍᴜsᴛ ʙᴇ ʙᴇᴛᴡᴇᴇɴ <code>1</code> ᴀɴᴅ <code>10080</code> ᴍɪɴᴜᴛᴇs.'
        await db.group_db.set_username_guard_settings(chat_id, mute_minutes=mins)
        return f'✅ <b>ᴍᴜᴛᴇ ᴅᴜʀᴀᴛɪᴏɴ</b> sᴇᴛ ᴛᴏ <code>{mins}m</code>.'

    if sub == 'allow':
        if len(args) < 2:
            return 'ᴜsᴀɢᴇ: <code>/usernameguard allow &lt;@username&gt;</code>'
        handle = _normalize_handle(args[1])
        if not handle:
            return '⚠️ ɪɴᴠᴀʟɪᴅ ᴜsᴇʀɴᴀᴍᴇ. ᴇxᴀᴍᴘʟᴇ: <code>/usernameguard allow @RepoStore</code>'
        settings = await db.group_db.get_username_guard_settings(chat_id)
        whitelist = list(settings.get('whitelist') or [])
        if handle not in whitelist:
            whitelist.append(handle)
            await db.group_db.set_username_guard_settings(chat_id, whitelist=whitelist)
        return f'✅ <code>@{handle}</code> ᴀᴅᴅᴇᴅ ᴛᴏ ᴀʟʟᴏᴡᴇᴅ ʟɪsᴛ ꜰᴏʀ ᴛʜɪs ɢʀᴏᴜᴘ.'

    if sub in ('disallow', 'unallow', 'remove', 'del'):
        if len(args) < 2:
            return 'ᴜsᴀɢᴇ: <code>/usernameguard disallow &lt;@username&gt;</code>'
        handle = _normalize_handle(args[1])
        if not handle:
            return '⚠️ ɪɴᴠᴀʟɪᴅ ᴜsᴇʀɴᴀᴍᴇ.'
        settings = await db.group_db.get_username_guard_settings(chat_id)
        whitelist = [u for u in (settings.get('whitelist') or []) if u != handle]
        await db.group_db.set_username_guard_settings(chat_id, whitelist=whitelist)
        return f'🗑️ <code>@{handle}</code> ʀᴇᴍᴏᴠᴇᴅ ꜰʀᴏᴍ ᴀʟʟᴏᴡᴇᴅ ʟɪsᴛ.'

    if sub == 'clearallow':
        await db.group_db.set_username_guard_settings(chat_id, whitelist=[])
        return '🧹 ᴀʟʟᴏᴡᴇᴅ @ᴜsᴇʀɴᴀᴍᴇ ʟɪsᴛ ᴄʟᴇᴀʀᴇᴅ ꜰᴏʀ ᴛʜɪs ɢʀᴏᴜᴘ.'

    return (
        'ᴜɴᴋɴᴏᴡɴ ᴏᴘᴛɪᴏɴ. ᴜsᴇ:\n'
        '<code>/usernameguard on|off|action|duration|allow|disallow|clearallow|status</code>'
    )


@app.on_message(filters.command(['usernameguard', 'nousername', 'blockusername']) & filters.group)
@admin_required
async def usernameguard_cmd(client, message, actor_id):
    text = await handle_usernameguard_command(client, message.chat.id, message.command[1:])
    await message.reply(text, parse_mode=enums.ParseMode.HTML)


@app.on_message(filters.group, group=16)
@app.on_edited_message(filters.group, group=16)
async def enforce_username_guard(client, message):
    # Cheap check first so DB and admin lookups only run when a mention exists.
    mentions, has_entity = extract_message_mentions(message)
    if not mentions and not has_entity:
        return

    settings = await db.group_db.get_username_guard_settings(message.chat.id)
    if not settings.get('enabled'):
        return

    if not has_disallowed_username(message, client=client, whitelist=settings.get('whitelist')):
        return

    if await _is_exempt(client, message):
        return

    try:
        await message.delete()
    except Exception as exc:
        logger.warning(
            'username guard could not delete message %s in chat %s: %s',
            message.id, message.chat.id, exc,
        )
        return

    action = settings.get('action', 'delete')
    mute_minutes = settings.get('mute_minutes', 60)
    applied = await _apply_action(client, message.chat.id, message.from_user, action, mute_minutes)

    # Stay completely silent in shadowmute mode so spammers are not tipped off.
    if action == 'shadowmute':
        return

    if action == 'delete' or not message.from_user or not applied:
        notice_text = '<b>@ᴜsᴇʀɴᴀᴍᴇ ᴍᴇɴᴛɪᴏɴs ᴀʀᴇ ɴᴏᴛ ᴀʟʟᴏᴡᴇᴅ ʜᴇʀᴇ ❌</b>'
    else:
        notice_text = (
            f'🚫 {message.from_user.mention} <b>{action}</b> ᴀᴘᴘʟɪᴇᴅ '
            f'(<code>@ᴜsᴇʀɴᴀᴍᴇ ɴᴏᴛ ᴀʟʟᴏᴡᴇᴅ</code>).'
        )

    try:
        notice = await send_guard_alert(client, 
            message.chat.id, notice_text, parse_mode=enums.ParseMode.HTML,
        )
    except Exception as exc:
        logger.warning('username guard notice failed in chat %s: %s', message.chat.id, exc)
