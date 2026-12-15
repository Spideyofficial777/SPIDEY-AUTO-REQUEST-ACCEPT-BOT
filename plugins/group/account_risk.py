"""New-account heuristic risk scoring on group join.

Scores newly joined accounts based on signals commonly seen in recreated
spam accounts (brand-new high Telegram User ID, missing profile photo,
missing username, suspicious/minimal name, scam/fake flags) and automatically
sandboxes (mutes), shadow-mutes, kicks, or bans accounts above the configured
risk threshold.

Commands (work in groups including anonymous admins, and in private chat):
* /accountrisk on|off
* /accountrisk threshold <20-100>
* /accountrisk action mute|shadowmute|kick|ban
* /accountrisk duration <1-1440>        (mute duration in minutes)
* /accountrisk newid <user_id_cutoff>   (IDs >= cutoff flagged as fresh)
* /accountrisk status
* /riskcheck [reply|@username|user_id]
"""
import logging
import re

from pyrogram import enums, filters
from pyrogram.types import ChatPermissions

from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import admin_required, resolve_target, until_date, USERNAME_RE, _StubUser
from .shadow_mute import apply_shadow_mute
from .alert_cleanup import send_guard_alert

logger = logging.getLogger(__name__)

_VALID_ACTIONS = {'mute', 'shadowmute', 'kick', 'ban'}
_MUTE_PERMS = ChatPermissions()
_DIGIT_HEAVY_RE = re.compile(r'\d{3,}')


def evaluate_user_risk(user, new_id_cutoff=7_000_000_000):
    """Return (score: int, reasons: list[str]) for a Pyrogram User object."""
    score = 0
    reasons = []

    user_id = getattr(user, 'id', 0) or 0
    if user_id >= new_id_cutoff:
        score += 35
        reasons.append(f'new account ID ({user_id})')

    if not getattr(user, 'photo', None):
        score += 25
        reasons.append('no profile photo')

    if not getattr(user, 'username', None):
        score += 20
        reasons.append('no username')

    first = (getattr(user, 'first_name', '') or '').strip()
    last = (getattr(user, 'last_name', '') or '').strip()
    if not last and (len(first) <= 2 or _DIGIT_HEAVY_RE.search(first)):
        score += 15
        reasons.append('suspicious/minimal name')

    if getattr(user, 'is_scam', False) or getattr(user, 'is_fake', False):
        score += 60
        reasons.append('flagged scam/fake by Telegram')

    if getattr(user, 'is_premium', False):
        score = max(0, score - 30)
        reasons.append('Telegram Premium (-30)')

    return min(score, 100), reasons


def _parse_int(value, minimum, maximum):
    try:
        num = int(value)
    except (TypeError, ValueError):
        return None
    if num < minimum or num > maximum:
        return None
    return num


async def _apply_risk_action(client, chat_id, user, settings, score):
    action = settings.get('action', 'mute')
    minutes = int(settings.get('mute_minutes', 30) or 30)
    try:
        if action == 'ban':
            await client.ban_chat_member(chat_id, user.id)
            await db.group_db.set_punishment(chat_id, user.id, 'ban', reason=f'account_risk:{score}')
            return True
        if action == 'kick':
            await client.ban_chat_member(chat_id, user.id)
            await client.unban_chat_member(chat_id, user.id)
            return True
        if action == 'shadowmute':
            return await apply_shadow_mute(client, chat_id, user.id, reason=f'account_risk:{score}')
        seconds = minutes * 60
        await client.restrict_chat_member(
            chat_id, user.id, _MUTE_PERMS, until_date=until_date(seconds),
        )
        await db.group_db.set_punishment(
            chat_id, user.id, 'mute', seconds, reason=f'account_risk:{score}',
        )
        return True
    except Exception:
        logger.debug('ᴀᴄᴄᴏᴜɴᴛʀɪsᴋ: ᴀᴄᴛɪᴏɴ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user.id, exc_info=True)
        return False


async def handle_accountrisk_command(client, chat_id, args):
    if not args:
        return (
            '<b>ᴀᴄᴄᴏᴜɴᴛ ʀɪsᴋ ɢᴜᴀʀᴅ ᴜsᴀɢᴇ</b>\n\n'
            '<code>/accountrisk on|off</code>\n'
            '<code>/accountrisk threshold &lt;20-100&gt;</code>\n'
            '<code>/accountrisk action mute|shadowmute|kick|ban</code>\n'
            '<code>/accountrisk duration &lt;1-1440&gt;</code> (ᴍɪɴᴜᴛᴇs)\n'
            '<code>/accountrisk newid &lt;user_id_cutoff&gt;</code>\n'
            '<code>/accountrisk status</code>\n'
            '<code>/riskcheck [reply|@username|user_id]</code>'
        )

    sub = args[0].lower()

    if sub in ('on', 'off'):
        enabled = sub == 'on'
        await db.group_db.set_risk_settings(chat_id, enabled=enabled)
        return f'✅ ᴀᴄᴄᴏᴜɴᴛ ʀɪsᴋ ɢᴜᴀʀᴅ {"ᴇɴᴀʙʟᴇᴅ" if enabled else "ᴅɪsᴀʙʟᴇᴅ"}.'

    if sub == 'threshold':
        val = _parse_int(args[1] if len(args) > 1 else None, 20, 100)
        if val is None:
            return 'ᴜsᴀɢᴇ: <code>/accountrisk threshold 20-100</code>'
        await db.group_db.set_risk_settings(chat_id, threshold=val)
        return f'✅ ʀɪsᴋ ᴛʜʀᴇsʜᴏʟᴅ sᴇᴛ ᴛᴏ <b>{val}/100</b>.'

    if sub == 'action':
        if len(args) < 2 or args[1].lower() not in _VALID_ACTIONS:
            return 'ᴜsᴀɢᴇ: <code>/accountrisk action mute|shadowmute|kick|ban</code>'
        act = args[1].lower()
        await db.group_db.set_risk_settings(chat_id, action=act)
        return f'✅ ʀɪsᴋ ᴀᴄᴛɪᴏɴ sᴇᴛ ᴛᴏ <b>{act}</b>.'

    if sub == 'duration':
        val = _parse_int(args[1] if len(args) > 1 else None, 1, 1440)
        if val is None:
            return 'ᴜsᴀɢᴇ: <code>/accountrisk duration 1-1440</code>'
        await db.group_db.set_risk_settings(chat_id, mute_minutes=val)
        return f'✅ sᴀɴᴅʙᴏx ᴍᴜᴛᴇ ᴅᴜʀᴀᴛɪᴏɴ sᴇᴛ ᴛᴏ <b>{val}m</b>.'

    if sub == 'newid':
        val = _parse_int(args[1] if len(args) > 1 else None, 100_000_000, 99_999_999_999)
        if val is None:
            return 'ᴜsᴀɢᴇ: <code>/accountrisk newid 7000000000</code>'
        await db.group_db.set_risk_settings(chat_id, new_id_cutoff=val)
        return f'✅ ɴᴇᴡ ᴀᴄᴄᴏᴜɴᴛ ɪᴅ ᴄᴜᴛᴏꜰꜰ sᴇᴛ ᴛᴏ <code>{val}</code>.'

    if sub == 'status':
        s = await db.group_db.get_risk_settings(chat_id)
        return (
            '<b>ᴀᴄᴄᴏᴜɴᴛ ʀɪsᴋ sᴛᴀᴛᴜs</b>\n\n'
            f'<b>sᴛᴀᴛᴜs:</b> {"ᴏɴ" if s["enabled"] else "ᴏꜰꜰ"}\n'
            f'<b>ᴛʜʀᴇsʜᴏʟᴅ:</b> {s["threshold"]}/100\n'
            f'<b>ᴀᴄᴛɪᴏɴ:</b> {s["action"]}\n'
            f'<b>ᴍᴜᴛᴇ ᴅᴜʀᴀᴛɪᴏɴ:</b> {s["mute_minutes"]}ᴍ\n'
            f'<b>ɴᴇᴡ ɪᴅ ᴄᴜᴛᴏꜰꜰ:</b> <code>{s["new_id_cutoff"]}</code>'
        )

    return 'ᴜɴᴋɴᴏᴡɴ ᴏᴘᴛɪᴏɴ. ᴜsᴇ <code>/accountrisk</code> ᴛᴏ sᴇᴇ ᴜsᴀɢᴇ.'


async def handle_riskcheck(client, chat_id, user):
    s = await db.group_db.get_risk_settings(chat_id)
    score, reasons = evaluate_user_risk(user, s['new_id_cutoff'])
    reason_text = ', '.join(reasons) if reasons else 'none'
    verdict = '⚠️ ʜɪɢʜ ʀɪsᴋ' if score >= s['threshold'] else '✅ ʟᴏᴡ ʀɪsᴋ'
    return (
        f'<b>ᴀᴄᴄᴏᴜɴᴛ ʀɪsᴋ ᴄʜᴇᴄᴋ</b>\n\n'
        f'<b>ᴜsᴇʀ:</b> {user.mention} (<code>{user.id}</code>)\n'
        f'<b>sᴄᴏʀᴇ:</b> {score}/100 (ᴛʜʀᴇsʜᴏʟᴅ: {s["threshold"]})\n'
        f'<b>sᴛᴀᴛᴜs:</b> {verdict}\n'
        f'<b>sɪɢɴᴀʟs:</b> {reason_text}'
    )


async def handle_riskcheck_private(client, chat_id, args):
    if not args:
        return 'ᴜsᴀɢᴇ: <code>/riskcheck &lt;@username|user_id&gt;</code>'
    candidate = args[0]
    is_username = bool(USERNAME_RE.match(candidate))
    is_id = candidate.lstrip('-').isdigit()
    if not (is_username or is_id):
        return 'ᴜsᴀɢᴇ: <code>/riskcheck &lt;@username|user_id&gt;</code>'
    try:
        user = await client.get_users(candidate if is_username else int(candidate))
    except Exception:
        if is_id:
            user = _StubUser(int(candidate))
        else:
            return 'ᴜsᴇʀ ɴᴏᴛ ꜰᴏᴜɴᴅ.'
    return await handle_riskcheck(client, chat_id, user)


@app.on_message(filters.command('accountrisk') & filters.group)
@admin_required
async def accountrisk_cmd(client, message, actor_id):
    result = await handle_accountrisk_command(client, message.chat.id, message.command[1:])
    await message.reply(result, parse_mode=enums.ParseMode.HTML)


@app.on_message(filters.command('riskcheck') & filters.group)
@admin_required
async def riskcheck_cmd(client, message, actor_id):
    user, _ = await resolve_target(client, message)
    if not user:
        return await message.reply('ʀᴇᴘʟʏ ᴛᴏ ᴀ ᴜsᴇʀ, ᴏʀ ɢɪᴠᴇ ᴀ ᴜsᴇʀɴᴀᴍᴇ/ᴜsᴇʀ ɪᴅ.')
    result = await handle_riskcheck(client, message.chat.id, user)
    await message.reply(result, parse_mode=enums.ParseMode.HTML)


@app.on_message(filters.new_chat_members & filters.group, group=13)
async def guard_new_account_risk(client, message):
    settings = await db.group_db.get_risk_settings(message.chat.id)
    if not settings.get('enabled', False):
        return

    threshold = int(settings.get('threshold', 60))
    cutoff = int(settings.get('new_id_cutoff', 7_000_000_000))

    for user in message.new_chat_members:
        if getattr(user, 'is_self', False) or getattr(user, 'is_bot', False):
            continue
        score, _ = evaluate_user_risk(user, cutoff)
        if score >= threshold:
            applied = await _apply_risk_action(client, message.chat.id, user, settings, score)
            if applied and settings['action'] != 'shadowmute':
                try:
                    await send_guard_alert(client, 
                        message.chat.id,
                        f'🛡️ {user.mention} <b>{settings["action"]}</b> ᴀᴘᴘʟɪᴇᴅ '
                        f'(ɴᴇᴡ ᴀᴄᴄᴏᴜɴᴛ ʀɪsᴋ sᴄᴏʀᴇ {score}/100).',
                        parse_mode=enums.ParseMode.HTML,
                    )
                except Exception:
                    pass
