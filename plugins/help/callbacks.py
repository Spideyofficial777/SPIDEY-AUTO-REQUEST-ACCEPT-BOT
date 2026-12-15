from pyrogram import filters, StopPropagation, enums
from pyrogram.errors import MessageNotModified

from Spidey.bot import SpideyBot as app
from . import formatter, keyboard, registry
from .access import resolve_role


def build_view(kind, arg, role="user"):
    if kind == "cat":
        key, page_index = arg if isinstance(arg, tuple) else (arg, 0)
        page = registry.get_page(key)
        if page is None:
            return formatter.not_found(key), keyboard.not_found()
        if not registry.can_access(page, role):
            return formatter.restricted(), keyboard.home(role)
        return formatter.category(key, page_index), keyboard.category(key, page_index, role)
    if kind == "cmd":
        key, cmd = arg
        page = registry.get_page(key)
        if page is not None and not registry.can_access(page, role):
            return formatter.restricted(), keyboard.home(role)
        return formatter.command(key, cmd), keyboard.command(key, role)
    if kind == "none":
        return formatter.not_found(arg), keyboard.not_found()
    return formatter.home(role), keyboard.home(role)


async def _edit(message, text, markup):
    try:
        await message.edit_text(
            text,
            reply_markup=markup,
            parse_mode=enums.ParseMode.HTML,
            disable_web_page_preview=True,
        )
    except MessageNotModified:
        pass


@app.on_callback_query(filters.regex(r"^hlp:"), group=-2)
async def on_help_callback(client, callback_query):
    data = callback_query.data
    parts = data.split(":")
    action = parts[1] if len(parts) > 1 else "home"

    if action == "noop":
        await callback_query.answer()
        raise StopPropagation

    if action == "close":
        try:
            await callback_query.message.delete()
        except Exception:
            await _edit(callback_query.message, formatter.closed(), None)
        await callback_query.answer()
        raise StopPropagation

    role = await resolve_role(client, callback_query=callback_query)

    if action == "cat" and len(parts) >= 4:
        key = parts[2]
        page = registry.get_page(key)
        if page is not None and not registry.can_access(page, role):
            await callback_query.answer("🔒 ᴀᴅᴍɪɴs ᴏɴʟʏ.", show_alert=True)
            raise StopPropagation
        try:
            page_index = int(parts[3])
        except ValueError:
            page_index = 0
        text, markup = build_view("cat", (key, page_index), role=role)
    else:
        text, markup = build_view("home", None, role=role)

    await _edit(callback_query.message, text, markup)
    await callback_query.answer()
    raise StopPropagation
