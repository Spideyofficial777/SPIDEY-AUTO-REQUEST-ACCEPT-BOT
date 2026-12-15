from pyrogram import filters, StopPropagation, enums

from Spidey.bot import SpideyBot as app
from . import search
from .access import resolve_role
from .callbacks import build_view


@app.on_message(filters.command("help"), group=-2)
async def help_command(client, message):
    role = await resolve_role(client, message=message)
    args = message.command[1:]
    if args:
        kind, arg = search.lookup(args[0])
        if kind == "cat":
            text, markup = build_view("cat", (arg, 0), role=role)
        elif kind == "cmd":
            text, markup = build_view("cmd", arg, role=role)
        else:
            text, markup = build_view("none", arg, role=role)
    else:
        text, markup = build_view("home", None, role=role)

    await message.reply_text(
        text,
        reply_markup=markup,
        parse_mode=enums.ParseMode.HTML,
        disable_web_page_preview=True,
    )
    raise StopPropagation
