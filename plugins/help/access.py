from pyrogram import enums

from configs import ADMINS
from ..group.helpers import is_admin, resolve_actor, _ANON_ADMIN_ID
from ..group.group_registry import manageable_groups


async def resolve_role(client, message=None, callback_query=None):
    """Return 'bot_admin', 'admin', or 'user' for the caller."""
    if callback_query is not None:
        user = callback_query.from_user
        chat = callback_query.message.chat if callback_query.message else None
        actor = user.id if user else None
    else:
        user = message.from_user if message else None
        chat = message.chat if message else None
        actor = resolve_actor(message) if message else None

    user_id = user.id if user else None
    if user_id and user_id in ADMINS:
        return "bot_admin"

    if chat and chat.type in (enums.ChatType.GROUP, enums.ChatType.SUPERGROUP):
        if actor == _ANON_ADMIN_ID:
            return "admin"
        if user_id and await is_admin(client, chat.id, user_id):
            return "admin"
        return "user"

    if chat and chat.type == enums.ChatType.PRIVATE and user_id:
        try:
            if await manageable_groups(client, user_id):
                return "admin"
        except Exception:
            pass
    return "user"
