"""Cross-account spam fingerprinting and fuzzy-match auto-enforcement.

Normalizes messages (stripping zero-width characters, Unicode homoglyphs,
extra whitespace and punctuation noise) and matches them against saved spam
fingerprints for the chat. When a recreated account posts the same or a
similar spam message (>= configured threshold), the bot deletes the message
and applies the configured action (ban, mute, or shadowmute).

Commands (work in groups including anonymous admins, and in private chat):
* /spamfp on|off
* /spamfp add [text]           (or reply to a spam message in a group)
* /spamfp del <number>
* /spamfp list
* /spamfp clear
* /spamfp threshold <60-95>
* /spamfp action ban|mute|shadowmute
* /spamfp status
"""
import difflib
import hashlib
import logging
import re
import unicodedata
from html import escape

from pyrogram import enums, filters
from pyrogram.types import ChatPermissions

from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import admin_required, can_target, until_date
from .helpers import _is_exempt
from .shadow_mute import apply_shadow_mute
from .alert_cleanup import send_guard_alert

logger = logging.getLogger(__name__)

_VALID_ACTIONS = {'ban', 'mute', 'shadowmute'}
_ZERO_WIDTH_RE = re.compile(r'[\u200b\u200c\u200d\u2060\ufeff\u00ad]')
_NOISE_RE = re.compile(r'[^\w\s]', re.UNICODE)
_SPACE_RE = re.compile(r'\s+')

# Common Cyrillic / Greek homoglyphs used by spammers to evade exact filters.
_HOMOGLYPHS = str.maketrans({
    'а': 'a', 'е': 'e', 'о': 'o', 'р': 'p', 'с': 'c', 'х': 'x', 'у': 'y',
    'і': 'i', 'ј': 'j', 'ѕ': 's', 'ԁ': 'd', 'ɡ': 'g', 'һ': 'h', 'ӏ': 'l',
    'α': 'a', 'ε': 'e', 'ο': 'o', 'ρ': 'p', 'τ': 't', 'υ': 'u', 'χ': 'x',
    'А': 'a', 'Е': 'e', 'О': 'o', 'Р': 'p', 'С': 'c', 'Х': 'x', 'У': 'y',
})


def normalize_spam_text(text):
    if not text:
        return ''
    cleaned = _ZERO_WIDTH_RE.sub('', text)
    cleaned = unicodedata.normalize('NFKC', cleaned)
    cleaned = cleaned.translate(_HOMOGLYPHS).lower()
    cleaned = _NOISE_RE.sub(' ', cleaned)
    cleaned = _SPACE_RE.sub(' ', cleaned).strip()
    return cleaned


def fingerprint_hash(normalized_text):
    return hashlib.sha1(normalized_text.encode('utf-8')).hexdigest()[:16]


def similarity_percent(text_a, text_b):
    if not text_a or not text_b:
        return 0.0
    if text_a == text_b:
        return 100.0
    return difflib.SequenceMatcher(None, text_a, text_b).ratio() * 100.0


def _parse_int(value, default, minimum, maximum):
    try:
        num = int(value)
    except (TypeError, ValueError):
        return default
    if num < minimum or num > maximum:
        return None
    return num


async def record_spam_fingerprint(chat_id, raw_text, added_by=None):
    normalized = normalize_spam_text(raw_text)
    if len(normalized) < 4:
        return None
    fp_hash = fingerprint_hash(normalized)
    sample = raw_text.strip()[:120]
    await db.group_db.add_spam_fingerprint(
        chat_id, fp_hash, normalized, sample, added_by=added_by,
    )
    return fp_hash


async def _enforce_action(client, chat_id, user, action, mute_seconds=3600):
    try:
        if action == 'ban':
            await client.ban_chat_member(chat_id, user.id)
            await db.group_db.set_punishment(chat_id, user.id, 'ban', reason='spam_fingerprint')
            return True
        if action == 'shadowmute':
            return await apply_shadow_mute(client, chat_id, user.id, reason='spam_fingerprint')
        await client.restrict_chat_member(
            chat_id, user.id, ChatPermissions(), until_date=until_date(mute_seconds),
        )
        await db.group_db.set_punishment(chat_id, user.id, 'mute', mute_seconds, reason='spam_fingerprint')
        return True
    except Exception:
        logger.debug('sᴘᴀᴍꜰᴘ: ᴀᴄᴛɪᴏɴ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user.id, exc_info=True)
        return False


async def handle_spamfp_command(client, chat_id, args, actor_id=None, reply_message=None):
    if not args:
        return (
            '<b>sᴘᴀᴍ ꜰɪɴɢᴇʀᴘʀɪɴᴛ ᴜsᴀɢᴇ</b>\n\n'
            '<code>/spamfp on|off</code>\n'
            '<code>/spamfp add [text]</code> (ᴏʀ ʀᴇᴘʟʏ ɪɴ ɢʀᴏᴜᴘ)\n'
            '<code>/spamfp del &lt;number&gt;</code>\n'
            '<code>/spamfp list</code>\n'
            '<code>/spamfp clear</code>\n'
            '<code>/spamfp threshold &lt;60-95&gt;</code>\n'
            '<code>/spamfp action ban|mute|shadowmute</code>\n'
            '<code>/spamfp status</code>'
        )

    sub = args[0].lower()

    if sub in ('on', 'off'):
        enabled = sub == 'on'
        await db.group_db.set_spam_fp_settings(chat_id, enabled=enabled)
        return f'✅ sᴘᴀᴍ ꜰɪɴɢᴇʀᴘʀɪɴᴛ {"ᴇɴᴀʙʟᴇᴅ" if enabled else "ᴅɪsᴀʙʟᴇᴅ"}.'

    if sub == 'threshold':
        if len(args) < 2:
            return 'ᴜsᴀɢᴇ: <code>/spamfp threshold 60-95</code>'
        val = _parse_int(args[1], None, 60, 95)
        if val is None:
            return 'ᴛʜʀᴇsʜᴏʟᴅ ᴍᴜsᴛ ʙᴇ ʙᴇᴛᴡᴇᴇɴ 60 ᴀɴᴅ 95.'
        await db.group_db.set_spam_fp_settings(chat_id, threshold=val)
        return f'✅ sᴘᴀᴍ ꜰɪɴɢᴇʀᴘʀɪɴᴛ ᴛʜʀᴇsʜᴏʟᴅ sᴇᴛ ᴛᴏ <b>{val}%</b>.'

    if sub == 'action':
        if len(args) < 2 or args[1].lower() not in _VALID_ACTIONS:
            return 'ᴜsᴀɢᴇ: <code>/spamfp action ban|mute|shadowmute</code>'
        act = args[1].lower()
        await db.group_db.set_spam_fp_settings(chat_id, action=act)
        return f'✅ sᴘᴀᴍ ꜰɪɴɢᴇʀᴘʀɪɴᴛ ᴀᴄᴛɪᴏɴ sᴇᴛ ᴛᴏ <b>{act}</b>.'

    if sub == 'add':
        raw_text = ' '.join(args[1:]).strip()
        target_user = None
        if not raw_text and reply_message is not None:
            raw_text = (reply_message.text or reply_message.caption or '').strip()
            target_user = getattr(reply_message, 'from_user', None)
        if not raw_text:
            return 'ʀᴇᴘʟʏ ᴛᴏ ᴀ sᴘᴀᴍ ᴍᴇssᴀɢᴇ ᴏʀ ᴜsᴇ <code>/spamfp add &lt;text&gt;</code>.'

        fp_hash = await record_spam_fingerprint(chat_id, raw_text, added_by=actor_id)
        if not fp_hash:
            return 'ᴛᴇxᴛ ɪs ᴛᴏᴏ sʜᴏʀᴛ ᴛᴏ ꜰɪɴɢᴇʀᴘʀɪɴᴛ (ᴍɪɴ 4 ᴄʜᴀʀᴀᴄᴛᴇʀs).'

        extra = ''
        if reply_message is not None:
            try:
                await reply_message.delete()
            except Exception:
                pass
            if target_user and actor_id is not None:
                ok, _ = await can_target(client, chat_id, actor_id, target_user.id)
                if ok:
                    settings = await db.group_db.get_spam_fp_settings(chat_id)
                    await _enforce_action(client, chat_id, target_user, settings['action'])
                    extra = f'\nᴀᴄᴛɪᴏɴ <b>{settings["action"]}</b> ᴀᴘᴘʟɪᴇᴅ ᴛᴏ {target_user.mention}.'

        return f'✅ sᴘᴀᴍ ꜰɪɴɢᴇʀᴘʀɪɴᴛ sᴀᴠᴇᴅ (<code>{fp_hash}</code>).{extra}'

    if sub == 'list':
        items = await db.group_db.list_spam_fingerprints(chat_id)
        if not items:
            return 'ɴᴏ sᴘᴀᴍ ꜰɪɴɢᴇʀᴘʀɪɴᴛs sᴀᴠᴇᴅ.'
        lines = [
            f'{idx}. <code>{item["fp_hash"]}</code> — {escape(item.get("sample", "")[:60])}'
            for idx, item in enumerate(items[:30], start=1)
        ]
        return '<b>sᴘᴀᴍ ꜰɪɴɢᴇʀᴘʀɪɴᴛs</b>\n\n' + '\n'.join(lines)

    if sub == 'del':
        if len(args) < 2:
            return 'ᴜsᴀɢᴇ: <code>/spamfp del &lt;number|hash&gt;</code>'
        token = args[1].strip()
        items = await db.group_db.list_spam_fingerprints(chat_id)
        target_hash = token
        if token.isdigit():
            idx = int(token) - 1
            if 0 <= idx < len(items):
                target_hash = items[idx]['fp_hash']
            else:
                return 'ɪɴᴠᴀʟɪᴅ ꜰɪɴɢᴇʀᴘʀɪɴᴛ ɴᴜᴍʙᴇʀ.'
        deleted = await db.group_db.delete_spam_fingerprint(chat_id, target_hash)
        return '✅ ꜰɪɴɢᴇʀᴘʀɪɴᴛ ʀᴇᴍᴏᴠᴇᴅ.' if deleted else 'ꜰɪɴɢᴇʀᴘʀɪɴᴛ ɴᴏᴛ ꜰᴏᴜɴᴅ.'

    if sub == 'clear':
        count = await db.group_db.clear_spam_fingerprints(chat_id)
        return f'✅ ᴄʟᴇᴀʀᴇᴅ <b>{count}</b> sᴘᴀᴍ ꜰɪɴɢᴇʀᴘʀɪɴᴛs.'

    if sub == 'status':
        settings = await db.group_db.get_spam_fp_settings(chat_id)
        items = await db.group_db.list_spam_fingerprints(chat_id)
        return (
            '<b>sᴘᴀᴍ ꜰɪɴɢᴇʀᴘʀɪɴᴛ sᴛᴀᴛᴜs</b>\n\n'
            f'<b>sᴛᴀᴛᴜs:</b> {"ᴏɴ" if settings["enabled"] else "ᴏꜰꜰ"}\n'
            f'<b>ᴛʜʀᴇsʜᴏʟᴅ:</b> {settings["threshold"]}%\n'
            f'<b>ᴀᴄᴛɪᴏɴ:</b> {settings["action"]}\n'
            f'<b>sᴀᴠᴇᴅ ꜰɪɴɢᴇʀᴘʀɪɴᴛs:</b> {len(items)}'
        )

    return 'ᴜɴᴋɴᴏᴡɴ ᴏᴘᴛɪᴏɴ. ᴜsᴇ <code>/spamfp</code> ᴛᴏ sᴇᴇ ᴜsᴀɢᴇ.'


@app.on_message(filters.command('spamfp') & filters.group)
@admin_required
async def spamfp_cmd(client, message, actor_id):
    result = await handle_spamfp_command(
        client,
        message.chat.id,
        message.command[1:],
        actor_id=actor_id,
        reply_message=message.reply_to_message,
    )
    await message.reply(result, parse_mode=enums.ParseMode.HTML)


@app.on_message(filters.group, group=12)
@app.on_edited_message(filters.group, group=12)
async def enforce_spam_fingerprint(client, message):
    raw_text = message.text or message.caption
    if not raw_text:
        return
    if await _is_exempt(client, message):
        return

    settings = await db.group_db.get_spam_fp_settings(message.chat.id)
    if not settings.get('enabled', True):
        return

    items = await db.group_db.list_spam_fingerprints(message.chat.id)
    if not items:
        return

    normalized = normalize_spam_text(raw_text)
    if len(normalized) < 4:
        return

    threshold = float(settings.get('threshold', 80))
    matched_ratio = 0.0
    for item in items:
        stored = item.get('normalized', '')
        if not stored:
            continue
        ratio = similarity_percent(normalized, stored)
        if ratio >= threshold:
            matched_ratio = ratio
            break

    if matched_ratio < threshold:
        return

    try:
        await message.delete()
    except Exception:
        pass

    if not message.from_user:
        return

    action = settings.get('action', 'ban')
    applied = await _enforce_action(client, message.chat.id, message.from_user, action)
    if applied and action != 'shadowmute':
        try:
            await send_guard_alert(client, 
                message.chat.id,
                f'🚫 {message.from_user.mention} <b>{action}</b> ᴀᴘᴘʟɪᴇᴅ '
                f'(sᴘᴀᴍ ꜰɪɴɢᴇʀᴘʀɪɴᴛ {matched_ratio:.0f}% ᴍᴀᴛᴄʜ).',
                parse_mode=enums.ParseMode.HTML,
            )
        except Exception:
            pass
