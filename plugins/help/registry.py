import importlib

_PAGE_MODULES = ("pages",)

_PAGES = {}
_ORDER = []
_COMMAND_INDEX = {}
_KEY_INDEX = {}
_ALIAS_INDEX = {}
_loaded = False

_ROLE_RANK = {"user": 0, "admin": 1, "bot_admin": 2}


class Command:
    __slots__ = ("name", "aliases", "purpose", "syntax", "permission",
                 "params", "examples", "notes")

    def __init__(self, name, purpose, syntax, permission, aliases=(),
                 params=(), examples=(), notes=""):
        self.name = name
        self.aliases = tuple(aliases)
        self.purpose = purpose
        self.syntax = syntax
        self.permission = permission
        self.params = tuple(params)
        self.examples = tuple(examples)
        self.notes = notes

    def names(self):
        return (self.name,) + self.aliases


class Page:
    __slots__ = ("key", "title", "emoji", "overview", "description",
                 "commands", "tips", "notes", "order", "aliases", "access")

    def __init__(self, key, title, emoji, overview, description, commands,
                 tips=(), notes=(), order=0, aliases=(), access="admin"):
        self.key = key
        self.title = title
        self.emoji = emoji
        self.overview = overview
        self.description = description
        self.commands = tuple(commands)
        self.tips = tuple(tips)
        self.notes = tuple(notes)
        self.order = order
        self.aliases = tuple(aliases)
        self.access = access


def can_access(page, role="user"):
    return _ROLE_RANK.get(role, 0) >= _ROLE_RANK.get(page.access, 1)


def register(page):
    if page.key in _PAGES:
        return
    _PAGES[page.key] = page
    _ORDER.append(page.key)
    _KEY_INDEX.setdefault(page.key.lower(), page.key)
    for alias in page.aliases:
        _ALIAS_INDEX.setdefault(alias.lower(), page.key)
    for cmd in page.commands:
        for name in cmd.names():
            _COMMAND_INDEX.setdefault(name.lower(), (page.key, cmd))


def ensure_loaded():
    global _loaded
    if _loaded:
        return
    _loaded = True
    for name in _PAGE_MODULES:
        importlib.import_module("." + name, __package__)


def all_pages(role="user"):
    ensure_loaded()
    return [
        _PAGES[key]
        for key in sorted(_ORDER, key=lambda k: (_PAGES[k].order, k))
        if can_access(_PAGES[key], role)
    ]


def get_page(key):
    ensure_loaded()
    return _PAGES.get(key)


def resolve_command(term):
    ensure_loaded()
    return _COMMAND_INDEX.get(term.lower().lstrip("/"))


def resolve_key(term):
    ensure_loaded()
    return _KEY_INDEX.get(term.lower().lstrip("/"))


def resolve_alias(term):
    ensure_loaded()
    return _ALIAS_INDEX.get(term.lower().lstrip("/"))
