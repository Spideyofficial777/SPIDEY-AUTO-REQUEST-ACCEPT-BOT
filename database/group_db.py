from datetime import datetime, timedelta, timezone


class GroupDB:
    def __init__(self, db):
        self.settings = db['Settings']
        self.warns = db['group_warnings']
        self.punishments = db['group_punishments']
        self.filters = db['group_filters']
        self.notes = db['group_notes']
        self.locks = db['group_locks']
        self.blacklist = db['group_blacklist']
        self.pending_filters = db['group_pending_filters']
        self.feds = db['group_federations']
        self.fed_subscriptions = db['group_fed_subscriptions']
        self.fed_bans = db['group_fed_bans']
        self.gbans = db['group_global_bans']
        self.gmutes = db['group_global_mutes']
        self.raid_settings = db['group_raid_settings']
        self.raid_state = db['group_raid_state']
        self.adult_strikes = db['group_adult_strikes']
        self.adult_words = db['group_adult_words']
        self.spam_fingerprints = db['group_spam_fingerprints']
        self.spam_fp_settings = db['group_spam_fp_settings']
        self.shadow_mutes = db['group_shadow_mutes']
        self.risk_settings = db['group_risk_settings']
        self.auto_guard_settings = db['group_auto_guard_settings']
        self.username_guard_settings = db['group_username_guard_settings']
        self.alert_cleanup_settings = db['group_alert_cleanup_settings']
        self.pending_alert_deletes = db['group_pending_alert_deletes']

    async def ensure_indexes(self):
        await self.warns.create_index([('chat_id', 1), ('user_id', 1)], unique=True)
        await self.punishments.create_index([('chat_id', 1), ('user_id', 1), ('kind', 1)], unique=True)
        await self.filters.create_index([('chat_id', 1), ('key', 1)], unique=True)
        await self.notes.create_index([('chat_id', 1), ('key', 1)], unique=True)
        await self.pending_filters.create_index('expires_at', expireAfterSeconds=0)
        await self.feds.create_index('fed_id', unique=True)
        await self.fed_subscriptions.create_index('chat_id', unique=True)
        await self.fed_subscriptions.create_index('fed_id')
        await self.fed_bans.create_index([('fed_id', 1), ('user_id', 1)], unique=True)
        await self.gbans.create_index('user_id', unique=True)
        await self.gmutes.create_index('user_id', unique=True)
        await self.raid_settings.create_index('chat_id', unique=True)
        await self.raid_state.create_index('chat_id', unique=True)
        await self.adult_strikes.create_index([('chat_id', 1), ('user_id', 1)], unique=True)
        await self.adult_words.create_index('chat_id', unique=True)
        await self.spam_fingerprints.create_index([('chat_id', 1), ('fp_hash', 1)], unique=True)
        await self.spam_fp_settings.create_index('chat_id', unique=True)
        await self.shadow_mutes.create_index([('chat_id', 1), ('user_id', 1)], unique=True)
        await self.risk_settings.create_index('chat_id', unique=True)
        await self.auto_guard_settings.create_index('chat_id', unique=True)
        await self.username_guard_settings.create_index('chat_id', unique=True)
        await self.alert_cleanup_settings.create_index('chat_id', unique=True)
        await self.pending_alert_deletes.create_index([('chat_id', 1), ('message_id', 1)], unique=True)
        await self.pending_alert_deletes.create_index('delete_at')

    async def add_warning(self, chat_id, user_id, admin_id, reason=''):
        item = {'admin_id': admin_id, 'reason': reason, 'at': datetime.now(timezone.utc)}
        await self.warns.update_one({'chat_id': chat_id, 'user_id': user_id}, {'$push': {'items': item}}, upsert=True)
        return await self.warning_count(chat_id, user_id)

    async def warning_count(self, chat_id, user_id):
        doc = await self.warns.find_one({'chat_id': chat_id, 'user_id': user_id})
        return len(doc.get('items', [])) if doc else 0

    async def remove_last_warning(self, chat_id, user_id):
        doc = await self.warns.find_one({'chat_id': chat_id, 'user_id': user_id})
        items = list(doc.get('items', [])) if doc else []
        if items:
            items.pop()
            if items:
                await self.warns.update_one({'chat_id': chat_id, 'user_id': user_id}, {'$set': {'items': items}})
            else:
                await self.warns.delete_one({'chat_id': chat_id, 'user_id': user_id})
        return len(items)

    async def reset_warnings(self, chat_id, user_id):
        await self.warns.delete_one({'chat_id': chat_id, 'user_id': user_id})

    async def set_punishment(self, chat_id, user_id, kind, seconds=None, admin_id=None, reason=''):
        until = datetime.now(timezone.utc) + timedelta(seconds=seconds) if seconds else None
        await self.punishments.update_one(
            {'chat_id': chat_id, 'user_id': user_id, 'kind': kind},
            {'$set': {'until': until, 'admin_id': admin_id, 'reason': reason, 'updated_at': datetime.now(timezone.utc)}},
            upsert=True,
        )

    async def clear_punishment(self, chat_id, user_id, kind):
        await self.punishments.delete_one({'chat_id': chat_id, 'user_id': user_id, 'kind': kind})


    async def create_pending_filter(self, token, user_id, key, data, expires_at):
        await self.pending_filters.update_one(
            {'token': token},
            {'$set': {'user_id': user_id, 'key': key, 'data': data, 'expires_at': expires_at}},
            upsert=True,
        )

    async def get_pending_filter(self, token, user_id):
        return await self.pending_filters.find_one({'token': token, 'user_id': user_id})

    async def delete_pending_filter(self, token, user_id):
        await self.pending_filters.delete_one({'token': token, 'user_id': user_id})

    async def set_filter(self, chat_id, key, data):
        await self.filters.update_one({'chat_id': chat_id, 'key': key}, {'$set': {'data': data}}, upsert=True)

    async def delete_filter(self, chat_id, key):
        return (await self.filters.delete_one({'chat_id': chat_id, 'key': key})).deleted_count

    async def list_filters(self, chat_id):
        return [d['key'] async for d in self.filters.find({'chat_id': chat_id}, {'key': 1}).sort('key', 1)]

    async def list_filters_full(self, chat_id):
        cursor = self.filters.find({'chat_id': chat_id}, {'_id': 0, 'chat_id': 0}).sort('key', 1)
        return [d async for d in cursor]

    async def match_filter(self, chat_id, text):
        import re
        docs = [d async for d in self.filters.find({'chat_id': chat_id})]
        docs.sort(key=lambda d: len(d.get('key', '')), reverse=True)
        for doc in docs:
            key = doc.get('key', '')
            if key and re.search(r'(?<!\w)' + re.escape(key) + r'(?!\w)', text, re.I):
                return doc.get('data')
        return None

    async def set_note(self, chat_id, key, data, repeat_enabled=False, repeat_interval=None, next_run=None):
        update = {
            'data': data,
            'repeat_enabled': bool(repeat_enabled),
        }
        if repeat_enabled:
            update['repeat_interval'] = repeat_interval
            update['next_run'] = next_run
            update['last_run'] = None
        else:
            update['repeat_interval'] = None
            update['next_run'] = None
        await self.notes.update_one({'chat_id': chat_id, 'key': key}, {'$set': update}, upsert=True)

    async def get_note(self, chat_id, key):
        doc = await self.notes.find_one({'chat_id': chat_id, 'key': key})
        return doc.get('data') if doc else None

    async def get_note_full(self, chat_id, key):
        return await self.notes.find_one({'chat_id': chat_id, 'key': key})

    async def delete_note(self, chat_id, key):
        return (await self.notes.delete_one({'chat_id': chat_id, 'key': key})).deleted_count

    async def list_notes(self, chat_id):
        return [d['key'] async for d in self.notes.find({'chat_id': chat_id}, {'key': 1}).sort('key', 1)]

    async def list_notes_full(self, chat_id):
        cursor = self.notes.find({'chat_id': chat_id}, {'_id': 0, 'chat_id': 0}).sort('key', 1)
        return [d async for d in cursor]

    async def list_repeat_notes(self, chat_id):
        cursor = self.notes.find({'chat_id': chat_id, 'repeat_enabled': True}).sort('key', 1)
        return [d async for d in cursor]

    async def set_repeat_state(self, chat_id, key, enabled, interval=None, next_run=None):
        update = {'repeat_enabled': bool(enabled)}
        if enabled:
            update['next_run'] = next_run
            if interval is not None:
                update['repeat_interval'] = interval
        else:
            update['next_run'] = None
        result = await self.notes.update_one({'chat_id': chat_id, 'key': key}, {'$set': update})
        return result.matched_count > 0

    async def get_due_repeat_notes(self, now):
        cursor = self.notes.find({'repeat_enabled': True, 'next_run': {'$lte': now}})
        return [d async for d in cursor]

    async def update_repeat_run(self, chat_id, key, last_run, next_run):
        await self.notes.update_one(
            {'chat_id': chat_id, 'key': key},
            {'$set': {'last_run': last_run, 'next_run': next_run}},
        )

    async def set_lock(self, chat_id, key, value):
        await self.locks.update_one({'chat_id': chat_id}, {'$set': {key: value}}, upsert=True)

    async def get_locks(self, chat_id):
        return await self.locks.find_one({'chat_id': chat_id}) or {}

    async def blacklist_word(self, chat_id, word, add=True):
        op = '$addToSet' if add else '$pull'
        await self.blacklist.update_one({'chat_id': chat_id}, {op: {'words': word}}, upsert=True)

    async def get_blacklist(self, chat_id):
        doc = await self.blacklist.find_one({'chat_id': chat_id})
        return doc.get('words', []) if doc else []

    # ------------------------------------------------------------------
    # Adult-content guard
    # ------------------------------------------------------------------

    async def bump_adult_warning(self, chat_id, user_id, warn_limit):
        from pymongo import ReturnDocument
        return await self.adult_strikes.find_one_and_update(
            {'chat_id': chat_id, 'user_id': user_id},
            {'$inc': {'warns': 1}, '$setOnInsert': {'mutes': 0, 'next_mute_at': warn_limit}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )

    async def record_adult_mute(self, chat_id, user_id, warns):
        # After a mute, the next offence gives one warning and mutes again.
        await self.adult_strikes.update_one(
            {'chat_id': chat_id, 'user_id': user_id},
            {'$inc': {'mutes': 1}, '$set': {'next_mute_at': warns + 1}},
        )

    async def get_adult_strikes(self, chat_id, user_id):
        return await self.adult_strikes.find_one({'chat_id': chat_id, 'user_id': user_id})

    async def reset_adult_strikes(self, chat_id, user_id):
        await self.adult_strikes.delete_one({'chat_id': chat_id, 'user_id': user_id})

    async def set_adult_word(self, chat_id, word, add=True):
        op = '$addToSet' if add else '$pull'
        await self.adult_words.update_one({'chat_id': chat_id}, {op: {'words': word}}, upsert=True)

    async def get_adult_words(self, chat_id):
        doc = await self.adult_words.find_one({'chat_id': chat_id})
        return doc.get('words', []) if doc else []

    # ------------------------------------------------------------------
    # Federation system
    # ------------------------------------------------------------------

    async def create_fed(self, fed_id, name, owner_id):
        doc = {
            'fed_id': fed_id,
            'name': name,
            'owner_id': owner_id,
            'admins': [],
            'created_at': datetime.now(timezone.utc),
        }
        await self.feds.update_one({'fed_id': fed_id}, {'$setOnInsert': doc}, upsert=True)
        return doc

    async def get_fed(self, fed_id):
        return await self.feds.find_one({'fed_id': fed_id})

    async def delete_fed(self, fed_id):
        deleted = (await self.feds.delete_one({'fed_id': fed_id})).deleted_count
        if deleted:
            await self.fed_subscriptions.delete_many({'fed_id': fed_id})
            await self.fed_bans.delete_many({'fed_id': fed_id})
        return deleted

    async def add_fed_admin(self, fed_id, user_id):
        result = await self.feds.update_one({'fed_id': fed_id}, {'$addToSet': {'admins': user_id}})
        return result.matched_count > 0

    async def remove_fed_admin(self, fed_id, user_id):
        result = await self.feds.update_one({'fed_id': fed_id}, {'$pull': {'admins': user_id}})
        return result.matched_count > 0

    async def is_fed_owner(self, fed_id, user_id):
        doc = await self.feds.find_one({'fed_id': fed_id, 'owner_id': user_id})
        return doc is not None

    async def is_fed_admin(self, fed_id, user_id):
        doc = await self.feds.find_one(
            {'fed_id': fed_id, '$or': [{'owner_id': user_id}, {'admins': user_id}]}
        )
        return doc is not None

    async def join_fed(self, chat_id, fed_id):
        await self.fed_subscriptions.update_one(
            {'chat_id': chat_id},
            {'$set': {'fed_id': fed_id, 'joined_at': datetime.now(timezone.utc)}},
            upsert=True,
        )

    async def leave_fed(self, chat_id):
        return (await self.fed_subscriptions.delete_one({'chat_id': chat_id})).deleted_count

    async def get_chat_fed(self, chat_id):
        doc = await self.fed_subscriptions.find_one({'chat_id': chat_id})
        return doc.get('fed_id') if doc else None

    async def list_fed_chats(self, fed_id):
        cursor = self.fed_subscriptions.find({'fed_id': fed_id}, {'chat_id': 1})
        return [d['chat_id'] async for d in cursor]

    async def count_fed_chats(self, fed_id):
        return await self.fed_subscriptions.count_documents({'fed_id': fed_id})

    async def fed_ban_user(self, fed_id, user_id, admin_id, reason=''):
        await self.fed_bans.update_one(
            {'fed_id': fed_id, 'user_id': user_id},
            {'$set': {
                'admin_id': admin_id,
                'reason': reason,
                'banned_at': datetime.now(timezone.utc),
            }},
            upsert=True,
        )

    async def fed_unban_user(self, fed_id, user_id):
        return (await self.fed_bans.delete_one({'fed_id': fed_id, 'user_id': user_id})).deleted_count

    async def get_fed_ban(self, fed_id, user_id):
        return await self.fed_bans.find_one({'fed_id': fed_id, 'user_id': user_id})

    async def is_fed_banned(self, fed_id, user_id):
        return await self.get_fed_ban(fed_id, user_id) is not None

    async def count_fed_bans(self, fed_id):
        return await self.fed_bans.count_documents({'fed_id': fed_id})

    # ------------------------------------------------------------------
    # Global ban / global mute (bot-wide, independent of federations)
    # ------------------------------------------------------------------

    async def add_gban(self, user_id, admin_id, reason=''):
        await self.gbans.update_one(
            {'user_id': user_id},
            {'$set': {'admin_id': admin_id, 'reason': reason, 'banned_at': datetime.now(timezone.utc)}},
            upsert=True,
        )

    async def remove_gban(self, user_id):
        return (await self.gbans.delete_one({'user_id': user_id})).deleted_count

    async def get_gban(self, user_id):
        return await self.gbans.find_one({'user_id': user_id})

    async def is_gbanned(self, user_id):
        return await self.get_gban(user_id) is not None

    async def list_gbans(self):
        return [d async for d in self.gbans.find({})]

    async def add_gmute(self, user_id, admin_id, reason=''):
        await self.gmutes.update_one(
            {'user_id': user_id},
            {'$set': {'admin_id': admin_id, 'reason': reason, 'muted_at': datetime.now(timezone.utc)}},
            upsert=True,
        )

    async def remove_gmute(self, user_id):
        return (await self.gmutes.delete_one({'user_id': user_id})).deleted_count

    async def get_gmute(self, user_id):
        return await self.gmutes.find_one({'user_id': user_id})

    async def is_gmuted(self, user_id):
        return await self.get_gmute(user_id) is not None

    async def list_gmutes(self):
        return [d async for d in self.gmutes.find({})]

    # ------------------------------------------------------------------
    # Anti-raid (join-flood detection + lockdown)
    # ------------------------------------------------------------------

    _RAID_DEFAULTS = {
        'enabled': False,
        'threshold': 6,
        'window': 10,
        'action': 'mute',
        'lockdown_minutes': 30,
    }

    async def get_raid_settings(self, chat_id):
        doc = await self.raid_settings.find_one({'chat_id': chat_id}) or {}
        merged = dict(self._RAID_DEFAULTS)
        merged.update({k: v for k, v in doc.items() if k not in ('_id', 'chat_id')})
        return merged

    async def set_raid_settings(self, chat_id, **fields):
        fields = {k: v for k, v in fields.items() if v is not None}
        if not fields:
            return
        await self.raid_settings.update_one({'chat_id': chat_id}, {'$set': fields}, upsert=True)

    async def start_raid_lockdown(self, chat_id, until, triggered_by='manual'):
        await self.raid_state.update_one(
            {'chat_id': chat_id},
            {'$set': {
                'until': until,
                'triggered_by': triggered_by,
                'started_at': datetime.now(timezone.utc),
            }},
            upsert=True,
        )

    async def clear_raid_lockdown(self, chat_id):
        return (await self.raid_state.delete_one({'chat_id': chat_id})).deleted_count

    async def get_raid_lockdown(self, chat_id):
        doc = await self.raid_state.find_one({'chat_id': chat_id})
        if not doc:
            return None
        until = doc.get('until')
        if until and until <= datetime.now(timezone.utc):
            await self.clear_raid_lockdown(chat_id)
            return None
        return doc

    # ------------------------------------------------------------------
    # Cross-account spam fingerprinting
    # ------------------------------------------------------------------

    _SPAM_FP_DEFAULTS = {
        'enabled': True,
        'threshold': 80,
        'action': 'ban',
    }

    async def get_spam_fp_settings(self, chat_id):
        doc = await self.spam_fp_settings.find_one({'chat_id': chat_id}) or {}
        merged = dict(self._SPAM_FP_DEFAULTS)
        merged.update({k: v for k, v in doc.items() if k not in ('_id', 'chat_id')})
        return merged

    async def set_spam_fp_settings(self, chat_id, **fields):
        fields = {k: v for k, v in fields.items() if v is not None}
        if not fields:
            return
        await self.spam_fp_settings.update_one({'chat_id': chat_id}, {'$set': fields}, upsert=True)

    async def add_spam_fingerprint(self, chat_id, fp_hash, normalized, sample, added_by=None):
        await self.spam_fingerprints.update_one(
            {'chat_id': chat_id, 'fp_hash': fp_hash},
            {'$set': {
                'normalized': normalized,
                'sample': sample,
                'added_by': added_by,
                'updated_at': datetime.now(timezone.utc),
            }},
            upsert=True,
        )

    async def list_spam_fingerprints(self, chat_id):
        cursor = self.spam_fingerprints.find({'chat_id': chat_id}).sort('updated_at', -1)
        return [d async for d in cursor]

    async def delete_spam_fingerprint(self, chat_id, fp_hash):
        return (await self.spam_fingerprints.delete_one({'chat_id': chat_id, 'fp_hash': fp_hash})).deleted_count

    async def clear_spam_fingerprints(self, chat_id):
        return (await self.spam_fingerprints.delete_many({'chat_id': chat_id})).deleted_count

    # ------------------------------------------------------------------
    # Silent / Shadow-mute trap
    # ------------------------------------------------------------------

    async def add_shadow_mute(self, chat_id, user_id, admin_id=None, reason=''):
        await self.shadow_mutes.update_one(
            {'chat_id': chat_id, 'user_id': user_id},
            {'$set': {
                'admin_id': admin_id,
                'reason': reason,
                'muted_at': datetime.now(timezone.utc),
            }},
            upsert=True,
        )

    async def remove_shadow_mute(self, chat_id, user_id):
        return (await self.shadow_mutes.delete_one({'chat_id': chat_id, 'user_id': user_id})).deleted_count

    async def is_shadow_muted(self, chat_id, user_id):
        return (await self.shadow_mutes.find_one({'chat_id': chat_id, 'user_id': user_id})) is not None

    async def list_shadow_mutes(self, chat_id):
        cursor = self.shadow_mutes.find({'chat_id': chat_id}).sort('muted_at', -1)
        return [d async for d in cursor]

    # ------------------------------------------------------------------
    # New-account risk scoring
    # ------------------------------------------------------------------

    _RISK_DEFAULTS = {
        'enabled': False,
        'threshold': 60,
        'action': 'mute',
        'mute_minutes': 30,
        'new_id_cutoff': 7_000_000_000,
    }

    async def get_risk_settings(self, chat_id):
        doc = await self.risk_settings.find_one({'chat_id': chat_id}) or {}
        merged = dict(self._RISK_DEFAULTS)
        merged.update({k: v for k, v in doc.items() if k not in ('_id', 'chat_id')})
        return merged

    async def set_risk_settings(self, chat_id, **fields):
        fields = {k: v for k, v in fields.items() if v is not None}
        if not fields:
            return
        await self.risk_settings.update_one({'chat_id': chat_id}, {'$set': fields}, upsert=True)

    # ------------------------------------------------------------------
    # Automation timing & cadence guard
    # ------------------------------------------------------------------

    _AUTO_GUARD_DEFAULTS = {
        'enabled': False,
        'join_trap_seconds': 20,
        'repeat_limit': 3,
        'cadence_enabled': True,
        'action': 'ban',
    }

    async def get_auto_guard_settings(self, chat_id):
        doc = await self.auto_guard_settings.find_one({'chat_id': chat_id}) or {}
        merged = dict(self._AUTO_GUARD_DEFAULTS)
        merged.update({k: v for k, v in doc.items() if k not in ('_id', 'chat_id')})
        return merged

    async def set_auto_guard_settings(self, chat_id, **fields):
        fields = {k: v for k, v in fields.items() if v is not None}
        if not fields:
            return
        await self.auto_guard_settings.update_one({'chat_id': chat_id}, {'$set': fields}, upsert=True)

    # ------------------------------------------------------------------
    # Per-group @username mention blocker
    # ------------------------------------------------------------------

    _USERNAME_GUARD_DEFAULTS = {
        'enabled': False,
        'action': 'delete',
        'mute_minutes': 60,
        'whitelist': [],
    }

    async def get_username_guard_settings(self, chat_id):
        doc = await self.username_guard_settings.find_one({'chat_id': chat_id}) or {}
        merged = dict(self._USERNAME_GUARD_DEFAULTS)
        merged.update({k: v for k, v in doc.items() if k not in ('_id', 'chat_id')})
        return merged

    async def set_username_guard_settings(self, chat_id, **fields):
        fields = {k: v for k, v in fields.items() if v is not None}
        if not fields:
            return
        await self.username_guard_settings.update_one({'chat_id': chat_id}, {'$set': fields}, upsert=True)

    # ------------------------------------------------------------------
    # Per-group guard alert auto-delete
    # ------------------------------------------------------------------

    _ALERT_CLEANUP_DEFAULTS = {
        'enabled': True,
        'delay_seconds': 1800,
    }

    async def get_alert_cleanup_settings(self, chat_id):
        doc = await self.alert_cleanup_settings.find_one({'chat_id': chat_id}) or {}
        merged = dict(self._ALERT_CLEANUP_DEFAULTS)
        merged.update({k: v for k, v in doc.items() if k not in ('_id', 'chat_id')})
        return merged

    async def set_alert_cleanup_settings(self, chat_id, **fields):
        fields = {k: v for k, v in fields.items() if v is not None}
        if not fields:
            return
        await self.alert_cleanup_settings.update_one({'chat_id': chat_id}, {'$set': fields}, upsert=True)

    async def add_pending_alert_delete(self, chat_id, message_id, delete_at):
        await self.pending_alert_deletes.update_one(
            {'chat_id': chat_id, 'message_id': message_id},
            {'$set': {'delete_at': delete_at}},
            upsert=True,
        )

    async def remove_pending_alert_delete(self, chat_id, message_id):
        await self.pending_alert_deletes.delete_one({'chat_id': chat_id, 'message_id': message_id})

    async def pop_due_alert_deletes(self, now):
        cursor = self.pending_alert_deletes.find({'delete_at': {'$lte': now}}).limit(100)
        items = [d async for d in cursor]
        if items:
            ids = [d['_id'] for d in items]
            await self.pending_alert_deletes.delete_many({'_id': {'$in': ids}})
        return items
