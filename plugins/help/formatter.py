from html import escape
from . import registry

COMMANDS_PER_PAGE = 3

_SMALL_CAPS = str.maketrans(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ",
)


def to_small_caps(text):
    return (text or "").translate(_SMALL_CAPS)


_TITLE = "🛡️ <b>" + to_small_caps("Spidey Help Centre") + "</b>"
_H_OVERVIEW = "<b>" + to_small_caps("Overview") + "</b>"
_H_DESCRIPTION = "<b>" + to_small_caps("Description") + "</b>"
_H_COMMANDS = "<b>" + to_small_caps("Commands") + "</b>"
_H_SYNTAX = to_small_caps("Syntax")
_H_ARGS = to_small_caps("Arguments")
_H_EXAMPLES = to_small_caps("Examples")
_H_PERMISSION = to_small_caps("Permission")
_H_NOTES = to_small_caps("Notes")
_H_TIPS = "<b>" + to_small_caps("Tips") + "</b>"
_H_PAGE_NOTES = "<b>" + to_small_caps("Notes") + "</b>"
_DIVIDER = "➖➖➖➖➖➖➖➖➖➖"


def _sc(text):
    return to_small_caps(text)


def _code(text):
    return "<code>" + escape(text) + "</code>"


def page_count(page):
    total = len(page.commands)
    if total <= COMMANDS_PER_PAGE:
        return 1
    return (total + COMMANDS_PER_PAGE - 1) // COMMANDS_PER_PAGE


def _render_command(cmd):
    lines = ["▸ " + _code("/" + cmd.name)]
    if cmd.aliases:
        lines.append(_sc("aliases: ") + ", ".join(_code("/" + a) for a in cmd.aliases))
    lines.append(_sc(cmd.purpose))
    lines.append("")
    lines.append("<b>" + _H_SYNTAX + ":</b> " + _code(cmd.syntax))
    if cmd.params:
        lines.append("<b>" + _H_ARGS + ":</b>")
        for param in cmd.params:
            lines.append("• " + _sc(param))
    if cmd.examples:
        lines.append("<b>" + _H_EXAMPLES + ":</b>")
        for example in cmd.examples:
            lines.append(_code(example))
    lines.append("<b>" + _H_PERMISSION + ":</b> " + _sc(cmd.permission))
    if cmd.notes:
        lines.append("<b>" + _H_NOTES + ":</b> " + _sc(cmd.notes))
    return "\n".join(lines)


def home(role="user"):
    pages = registry.all_pages(role)
    command_total = sum(len(p.commands) for p in pages)
    role_note = (
        "Showing user and admin categories."
        if role in ("admin", "bot_admin")
        else "Showing public user commands only. Admin commands are restricted to group admins."
    )
    lines = [
        _TITLE,
        "",
        _sc("Choose a category below to view its commands, syntax and examples."),
        _sc(role_note),
        "",
        _sc(f"{len(pages)} categories") + " • " + _sc(f"{command_total} commands"),
        "",
        _DIVIDER,
        _sc("Tap a category to open it, or type ") + _code("/help <command>")
        + _sc(" to jump straight to any command."),
    ]
    return "\n".join(lines)


def category(key, page_index):
    page = registry.get_page(key)
    if page is None:
        return not_found(key)
    total_pages = page_count(page)
    index = max(0, min(page_index, total_pages - 1))
    start = index * COMMANDS_PER_PAGE
    chunk = page.commands[start:start + COMMANDS_PER_PAGE]

    lines = [page.emoji + " <b>" + _sc(page.title) + "</b>"]
    if index == 0:
        lines += [
            "",
            _H_OVERVIEW,
            _sc(page.overview),
            "",
            _H_DESCRIPTION,
            _sc(page.description),
        ]
    lines += ["", _H_COMMANDS + _sc(f"  ({index + 1}/{total_pages})"), ""]
    lines.append(("\n" + _DIVIDER + "\n").join(_render_command(cmd) for cmd in chunk))

    if index == total_pages - 1:
        if page.tips:
            lines += ["", _H_TIPS]
            for tip in page.tips:
                lines.append("• " + _sc(tip))
        if page.notes:
            lines += ["", _H_PAGE_NOTES]
            for note in page.notes:
                lines.append("• " + _sc(note))
    return "\n".join(lines)


def command(key, cmd):
    page = registry.get_page(key)
    header = cmd.name if page is None else page.emoji + " <b>" + _sc(page.title) + "</b>"
    lines = [
        header if page is not None else _code("/" + cmd.name),
        "",
        _render_command(cmd),
    ]
    return "\n".join(lines)


def restricted():
    return "\n".join([
        "🔒 <b>" + _sc("Admins only") + "</b>",
        "",
        _sc("Only group administrators can view admin commands."),
    ])


def not_found(term):
    return "\n".join([
        "⚠️ <b>" + _sc("Command not found") + "</b>",
        "",
        _sc("No help entry matches ") + _code(term) + ".",
        "",
        _sc("Use ") + _code("/help") + _sc(" to browse available categories."),
    ])


def closed():
    return _sc("Help closed. Type ") + "<code>/help</code>" + _sc(" to open it again.")
