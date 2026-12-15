import time
import logging
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

from pyrogram import filters, enums
from pyrogram.types import ChatPermissions
from Spidey.bot import SpideyBot as app
from database.database import db
from .helpers import admin_required, until_date

logger = logging.getLogger(__name__)

# In-memory join timestamps per chat, mirroring the antiflood._hits pattern.
# Only used to *detect* a flood; the authoritative lockdown state is
# persisted in group_db so it survives a restart.
_joins = defaultdict(lambda: deque(maxlen=100))

_VALID_ACTIONS = {'mute', 'kick'}
_MUTE_PERMS = ChatPermissions()


def _parse_int(value, default, minimum=1, maximum=None):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    if number < minimum:
        return default
    if maximum is not None and number > maximum:
        return maximum
    return number


async def _apply_raid_action(client, chat_id, user, action):
    try:
        if action == 'kick':
            await client.ban_chat_member(chat_id, user.id)
            await client.unban_chat_member(chat_id, user.id)
        else:
            await client.restrict_chat_member(
                chat_id, user.id, _MUTE_PERMS, until_date=until_date(3600)
            )
    except Exception:
        logger.debug('ᴀɴᴛɪʀᴀɪᴅ: ᴀᴄᴛɪᴏɴ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s ᴜsᴇʀ=%s', chat_id, user.id, exc_info=True)


@app.on_message(filters.command('antiraid') & filters.group)
@admin_required
async def antiraid_cmd(client, message, actor_id):

    if len(message.command) < 2:
        return await message.reply(
            'ᴜsᴀɢᴇ:\n'
            '<code>/antiraid on [threshold] [window_seconds]</code>\n'
            '<code>/antiraid off</code>\n'
            '<code>/antiraid action mute|kick</code>\n'
            '<code>/antiraid status</code>',
            parse_mode=enums.ParseMode.HTML,
        )

    sub = message.command[1].lower()

    if sub == 'status':
        settings = await db.group_db.get_raid_settings(message.chat.id)
        lockdown = await db.group_db.get_raid_lockdown(message.chat.id)
        lock_line = 'ɪɴᴀᴄᴛɪᴠᴇ'
        if lockdown:
            remaining = int((lockdown['until'] - datetime.now(timezone.utc)).total_seconds())
            lock_line = f'ᴀᴄᴛɪᴠᴇ ({max(remaining, 0)}s ʀᴇᴍᴀɪɴɪɴɢ, ᴛʀɪɢɢᴇʀᴇᴅ ʙʏ {lockdown.get("triggered_by")})'
        return await message.reply(
            '<b>ᴀɴᴛɪ-ʀᴀɪᴅ sᴛᴀᴛᴜs</b>\n\n'
            f'<b>ᴀᴜᴛᴏ-ᴅᴇᴛᴇᴄᴛ:</b> {"ᴏɴ" if settings["enabled"] else "ᴏꜰꜰ"}\n'
            f'<b>ᴛʜʀᴇsʜᴏʟᴅ:</b> {settings["threshold"]} ᴊᴏɪɴs / {settings["window"]}s\n'
            f'<b>ᴀᴄᴛɪᴏɴ:</b> {settings["action"]}\n'
            f'<b>ʟᴏᴄᴋᴅᴏᴡɴ ᴅᴜʀᴀᴛɪᴏɴ:</b> {settings["lockdown_minutes"]}ᴍ\n'
            f'<b>ʟᴏᴄᴋᴅᴏᴡɴ:</b> {lock_line}',
            parse_mode=enums.ParseMode.HTML,
        )

    if sub == 'action':
        if len(message.command) < 3 or message.command[2].lower() not in _VALID_ACTIONS:
            return await message.reply('ᴜsᴀɢᴇ: /antiraid action mute|kick')
        await db.group_db.set_raid_settings(message.chat.id, action=message.command[2].lower())
        return await message.reply(f'ʀᴀɪᴅ ᴀᴄᴛɪᴏɴ sᴇᴛ ᴛᴏ {message.command[2].lower()}.')

    if sub == 'off':
        await db.group_db.set_raid_settings(message.chat.id, enabled=False)
        return await message.reply('ᴀɴᴛɪ-ʀᴀɪᴅ ᴀᴜᴛᴏ-ᴅᴇᴛᴇᴄᴛɪᴏɴ ᴅɪsᴀʙʟᴇᴅ.')

    if sub == 'on':
        threshold = _parse_int(message.command[2] if len(message.command) > 2 else None, 6, minimum=3, maximum=50)
        window = _parse_int(message.command[3] if len(message.command) > 3 else None, 10, minimum=3, maximum=120)
        await db.group_db.set_raid_settings(message.chat.id, enabled=True, threshold=threshold, window=window)
        return await message.reply(
            f'✅ ᴀɴᴛɪ-ʀᴀɪᴅ ᴀᴜᴛᴏ-ᴅᴇᴛᴇᴄᴛɪᴏɴ ᴇɴᴀʙʟᴇᴅ: {threshold} ᴊᴏɪɴs ᴡɪᴛʜɪɴ {window}s ᴛʀɪɢɢᴇʀs ʟᴏᴄᴋᴅᴏᴡɴ.'
        )

    return await message.reply('ᴜɴᴋɴᴏᴡɴ ᴏᴘᴛɪᴏɴ. ᴜsᴇ ᴏɴ, ᴏꜰꜰ, ᴀᴄᴛɪᴏɴ, ᴏʀ sᴛᴀᴛᴜs.')


@app.on_message(filters.command('raidmode') & filters.group)
@admin_required
async def raidmode_cmd(client, message, actor_id):

    if len(message.command) < 2 or message.command[1].lower() not in ('on', 'off'):
        return await message.reply('ᴜsᴀɢᴇ: /raidmode on [minutes] | /raidmode off')

    if message.command[1].lower() == 'off':
        cleared = await db.group_db.clear_raid_lockdown(message.chat.id)
        return await message.reply('✅ ʀᴀɪᴅ ʟᴏᴄᴋᴅᴏᴡɴ ʟɪꜰᴛᴇᴅ.' if cleared else 'ɴᴏ ᴀᴄᴛɪᴠᴇ ʟᴏᴄᴋᴅᴏᴡɴ.')

    settings = await db.group_db.get_raid_settings(message.chat.id)
    minutes = _parse_int(
        message.command[2] if len(message.command) > 2 else None,
        settings['lockdown_minutes'], minimum=1, maximum=1440,
    )
    until = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    await db.group_db.start_raid_lockdown(message.chat.id, until, triggered_by='manual')
    await message.reply(
        f'🔒 ʀᴀɪᴅ ʟᴏᴄᴋᴅᴏᴡɴ ᴀᴄᴛɪᴠᴀᴛᴇᴅ ꜰᴏʀ {minutes} ᴍɪɴᴜᴛᴇs. '
        f'ɴᴇᴡ ᴍᴇᴍʙᴇʀs ᴡɪʟʟ ʙᴇ {settings["action"]}ᴅ ᴏɴ ᴊᴏɪɴ.'
    )


@app.on_message(filters.new_chat_members & filters.group, group=7)
async def raid_join_guard(client, message):
    chat_id = message.chat.id
    settings = await db.group_db.get_raid_settings(chat_id)
    lockdown = await db.group_db.get_raid_lockdown(chat_id)

    if lockdown:
        for user in message.new_chat_members:
            await _apply_raid_action(client, chat_id, user, settings['action'])
        return

    if not settings['enabled']:
        return

    now = time.monotonic()
    queue = _joins[chat_id]
    for _ in message.new_chat_members:
        queue.append(now)
    while queue and now - queue[0] > settings['window']:
        queue.popleft()

    if len(queue) >= settings['threshold']:
        queue.clear()
        until = datetime.now(timezone.utc) + timedelta(minutes=settings['lockdown_minutes'])
        await db.group_db.start_raid_lockdown(chat_id, until, triggered_by='auto')
        for user in message.new_chat_members:
            await _apply_raid_action(client, chat_id, user, settings['action'])
        try:
            await message.reply(
                f'🚨 <b>ʀᴀɪᴅ ᴅᴇᴛᴇᴄᴛᴇᴅ.</b> ʟᴏᴄᴋᴅᴏᴡɴ ᴇɴᴀʙʟᴇᴅ ꜰᴏʀ {settings["lockdown_minutes"]} ᴍɪɴᴜᴛᴇs. '
                f'ɴᴇᴡ ᴊᴏɪɴs ᴡɪʟʟ ʙᴇ {settings["action"]}ᴅ ᴀᴜᴛᴏᴍᴀᴛɪᴄᴀʟʟʏ.',
                parse_mode=enums.ParseMode.HTML,
            )
        except Exception:
            logger.debug('ᴀɴᴛɪʀᴀɪᴅ: ᴀʟᴇʀᴛ sᴇɴᴅ ꜰᴀɪʟᴇᴅ ᴄʜᴀᴛ=%s', chat_id, exc_info=True)
