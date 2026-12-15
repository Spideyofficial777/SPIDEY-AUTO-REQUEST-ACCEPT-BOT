from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from . import registry, formatter
from .formatter import to_small_caps

_BACK = "‹ " + to_small_caps("Back")
_HOME = "⌂ " + to_small_caps("Home")
_CLOSE = "✕ " + to_small_caps("Close")
_PREV = "‹ " + to_small_caps("Prev")
_NEXT = to_small_caps("Next") + " ›"


def home(role="user"):
    rows = []
    row = []
    for page in registry.all_pages(role):
        row.append(InlineKeyboardButton(
            page.emoji + " " + to_small_caps(page.title),
            callback_data="hlp:cat:" + page.key + ":0",
        ))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(_CLOSE, callback_data="hlp:close")])
    return InlineKeyboardMarkup(rows)


def category(key, page_index, role="user"):
    page = registry.get_page(key)
    if page is None or not registry.can_access(page, role):
        return home(role)
    total = formatter.page_count(page)
    index = max(0, min(page_index, total - 1))

    rows = []
    if total > 1:
        prev_data = "hlp:cat:" + key + ":" + str(index - 1) if index > 0 else "hlp:noop"
        next_data = "hlp:cat:" + key + ":" + str(index + 1) if index < total - 1 else "hlp:noop"
        rows.append([
            InlineKeyboardButton(_PREV, callback_data=prev_data),
            InlineKeyboardButton(str(index + 1) + " / " + str(total), callback_data="hlp:noop"),
            InlineKeyboardButton(_NEXT, callback_data=next_data),
        ])
    rows.append([
        InlineKeyboardButton(_BACK, callback_data="hlp:home"),
        InlineKeyboardButton(_HOME, callback_data="hlp:home"),
        InlineKeyboardButton(_CLOSE, callback_data="hlp:close"),
    ])
    return InlineKeyboardMarkup(rows)


def command(key, role="user"):
    page = registry.get_page(key)
    back_data = "hlp:cat:" + key + ":0" if (page and registry.can_access(page, role)) else "hlp:home"
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(_BACK, callback_data=back_data),
        InlineKeyboardButton(_HOME, callback_data="hlp:home"),
        InlineKeyboardButton(_CLOSE, callback_data="hlp:close"),
    ]])


def not_found():
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(_HOME, callback_data="hlp:home"),
        InlineKeyboardButton(_CLOSE, callback_data="hlp:close"),
    ]])
