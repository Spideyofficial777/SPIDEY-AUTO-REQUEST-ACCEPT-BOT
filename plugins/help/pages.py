"""Help pages strictly matching working commands in Spidey Bot."""
from .registry import Command, Page, register

# ------------------------------------------------------------------
# PUBLIC / NORMAL USER PAGES (access="user")
# ------------------------------------------------------------------

register(Page(
    key="general",
    title="General",
    emoji="⚙️",
    order=1,
    access="user",
    aliases=("basic", "user"),
    overview="Basic commands available to every member.",
    description="Start the bot, browse help, inspect user info, or report rule-breakers to group admins.",
    commands=(
        Command("start", "Start the bot and view the welcome menu.", "/start", "Everyone", examples=("/start",)),
        Command("help", "Open the interactive help menu or jump directly to a command.", "/help [command|category]", "Everyone", examples=("/help", "/help report")),
        Command("info", "View Telegram profile details of a user.", "/info [reply|@username|user_id]", "Everyone", examples=("/info", "/info @username")),
        Command("report", "Alert group admins about a rule-breaking message.", "/report (reply to message)", "Everyone", examples=("(reply) /report", "@admin")),
    ),
))

register(Page(
    key="groupinfo",
    title="Group Info",
    emoji="📋",
    order=2,
    access="user",
    aliases=("rules", "status"),
    overview="Read-only group commands anyone can check.",
    description="Check your warnings, read saved notes and filters, or view the group's active locks, adult words, and federation info.",
    commands=(
        Command("warnings", "Check your own or a replied user's warning count.", "/warnings [reply]", "Everyone", examples=("/warnings",)),
        Command("notes", "List all saved notes in this group.", "/notes", "Everyone", examples=("/notes",)),
        Command("get", "Retrieve a saved group note by name.", "/get <name>", "Everyone", examples=("/get rules",)),
        Command("filters", "List active auto-reply filters in this group.", "/filters", "Everyone", examples=("/filters",)),
        Command("locks", "Show which content types (links, media, forwards) are locked.", "/locks", "Everyone", examples=("/locks",)),
        Command("blacklists", "View blacklisted words in this group.", "/blacklists", "Everyone", examples=("/blacklists",)),
        Command("adultwords", "View adult-guard word list count/status.", "/adultwords", "Everyone", examples=("/adultwords",)),
        Command("greetingsettings", "View welcome, goodbye, and antiflood settings.", "/greetingsettings", "Everyone", examples=("/greetingsettings",)),
        Command("finfo", "View federation information.", "/finfo [fed_id]", "Everyone", examples=("/finfo",)),
    ),
))

# ------------------------------------------------------------------
# GROUP ADMIN PAGES (access="admin" — hidden from normal users)
# ------------------------------------------------------------------

register(Page(
    key="private",
    title="Private Control",
    emoji="📱",
    order=3,
    access="admin",
    aliases=("pm", "mygroups"),
    overview="Manage your groups directly from private chat.",
    description="Admins (including anonymous group admins) can view all registered groups and pin an active group in PM.",
    commands=(
        Command("mygroups", "List all manageable groups and switch your active group in PM.", "/mygroups", "Group administrator (PM)", examples=("/mygroups",)),
    ),
    tips=("Send /locks once inside a new group so the bot registers it for PM control.",),
))

register(Page(
    key="antispam",
    title="Anti-Spam & Guards",
    emoji="🚫",
    order=4,
    access="admin",
    aliases=("spam", "spamfp", "autoguard", "shadowmute", "accountrisk", "flood", "usernameguard", "nousername", "alertclean", "cleanalerts"),
    overview="High-level defenses against automated and recreated spam accounts.",
    description="Includes cross-account fuzzy spam fingerprinting, silent shadow-mute traps, new-account risk scoring, automation guard, @username blocker, alert auto-delete, antiflood, and blacklists.",
    commands=(
        Command("spamfp", "Cross-account fuzzy spam fingerprinting (catches recreated accounts on first message).", "/spamfp on|off|add|del|list|clear|threshold|action|status", "Group administrator (Group + PM)", examples=("/spamfp on", "(reply) /spamfp add", "/spamfp action shadowmute")),
        Command("shadowmute", "Silently mute a spammer without posting any public alert in the group.", "/shadowmute <user> [reason]", "Group administrator (Group + PM)", aliases=("smute",), examples=("(reply) /shadowmute", "/smute @spammer")),
        Command("unshadowmute", "Remove a user from shadow-mute and restore permissions.", "/unshadowmute <user>", "Group administrator (Group + PM)", aliases=("unsmute",), examples=("/unshadowmute @user",)),
        Command("shadowmutes", "List all shadow-muted users in the group.", "/shadowmutes", "Group administrator (Group + PM)", aliases=("smutes",), examples=("/shadowmutes",)),
        Command("accountrisk", "Score newly joined accounts (new ID, no photo/username) and auto-mute/ban high-risk joins.", "/accountrisk on|off|threshold|action|duration|newid|status", "Group administrator (Group + PM)", examples=("/accountrisk on", "/accountrisk action shadowmute")),
        Command("riskcheck", "Check any user's heuristic risk score and signals.", "/riskcheck <user>", "Group administrator (Group + PM)", examples=("(reply) /riskcheck", "/riskcheck @username")),
        Command("autoguard", "Detect automation via join-to-message trap, rapid duplicate spam, and robotic cadence.", "/autoguard on|off|jointrap|repeat|cadence|action|status", "Group administrator (Group + PM)", examples=("/autoguard on", "/autoguard action shadowmute")),
        Command("usernameguard", "Manually toggle per-group blocking of @username mentions (with delete/mute/shadowmute/ban and allowlist).", "/usernameguard on|off|action|duration|allow|disallow|clearallow|status", "Group administrator (Group + PM)", aliases=("nousername", "blockusername"), examples=("/usernameguard on", "/usernameguard off", "/usernameguard action shadowmute")),
        Command("alertclean", "Auto-delete bot guard alerts after a configurable delay (default 30m) with live inline buttons.", "/alertclean [30s|5m|30m|1h|on|off|status]", "Group administrator (Group + PM)", aliases=("autodeletealerts", "cleanalerts"), examples=("/alertclean", "/alertclean 30m", "/alertclean off")),
        Command("antiflood", "Mute users who send too many messages within 10 seconds.", "/antiflood <0|3-20>", "Group administrator (Group + PM)", examples=("/antiflood 3", "/antiflood 0")),
        Command("blacklist", "Auto-delete messages containing a blacklisted word or phrase.", "/blacklist <word>", "Group administrator (Group + PM)", aliases=("unblacklist",), examples=("/blacklist promo", "/unblacklist promo")),
    ),
))

register(Page(
    key="protection",
    title="Raid, Locks & Adult",
    emoji="🛡️",
    order=5,
    access="admin",
    aliases=("locks", "raid", "antiraid", "adult"),
    overview="Stop join raids, lock media/links, and block adult content.",
    description="Configure automatic raid lockdown, always-on link guard and content locks, and escalating adult-content strikes.",
    commands=(
        Command("antiraid", "Auto-detect mass join raids and trigger lockdown.", "/antiraid on|off|action|status", "Group administrator", examples=("/antiraid on 6 10", "/antiraid action kick")),
        Command("raidmode", "Manually enable or lift raid lockdown.", "/raidmode on [minutes] | off", "Group administrator", examples=("/raidmode on 60", "/raidmode off")),
        Command("lock", "Lock or unlock links, photo, video, sticker, gif, forward, document, etc.", "/lock <type> | /unlock <type>", "Group administrator (Group + PM)", aliases=("unlock",), examples=("/lock links", "/lock forward", "/unlock photo")),
        Command("adultword", "Add or remove custom adult words for this group.", "/adultword add|del <word>", "Group administrator", examples=("/adultword add badword",)),
        Command("strikes", "Check or reset a user's adult-guard strikes.", "/strikes [user] | /resetstrikes [user]", "Group administrator", aliases=("resetstrikes",), examples=("(reply) /strikes", "(reply) /resetstrikes")),
    ),
))

register(Page(
    key="cleanup",
    title="Cleanup Tools",
    emoji="🧹",
    order=6,
    access="admin",
    aliases=("deleted", "zombies", "bots"),
    overview="Scan and remove deleted accounts and unwanted bots.",
    description="Filter all Telegram Deleted Accounts (zombies) and remove them safely with FloodWait protection, or clean up other bots.",
    commands=(
        Command("deletedlist", "Scan and list all deleted accounts in the group.", "/deletedlist", "Group administrator (Group + PM)", aliases=("deletedaccs", "zombies"), examples=("/deletedlist",)),
        Command("removedeleted", "Remove all non-admin deleted accounts from the group.", "/removedeleted", "Group administrator (Group + PM)", aliases=("cleandeleted", "removezombies"), examples=("/removedeleted",)),
        Command("botlist", "List all bots currently in the group.", "/botlist", "Group administrator", examples=("/botlist",)),
        Command("removebots", "Kick all other bots from the group.", "/removebots", "Group administrator", examples=("/removebots",)),
    ),
))

register(Page(
    key="moderation",
    title="Moderation",
    emoji="🔨",
    order=7,
    access="admin",
    aliases=("mod", "ban", "mute", "warn"),
    overview="Ban, mute, kick, warn, and purge messages.",
    description="Standard moderation toolkit supporting group admins and anonymous admins.",
    commands=(
        Command("ban", "Permanently ban or temporarily ban a member.", "/ban (reply) [reason] | /tban <dur>", "Group administrator", aliases=("tban", "unban"), examples=("(reply) /ban spam", "(reply) /tban 2h")),
        Command("mute", "Mute or temporarily mute a member.", "/mute (reply) [reason] | /tmute <dur>", "Group administrator", aliases=("tmute", "unmute"), examples=("(reply) /mute", "(reply) /tmute 30m")),
        Command("kick", "Kick a member from the group (can rejoin).", "/kick <user> [reason]", "Group administrator", examples=("(reply) /kick",)),
        Command("warn", "Issue a warning (3 warnings auto-ban).", "/warn (reply) [reason]", "Group administrator", aliases=("unwarn", "resetwarns"), examples=("(reply) /warn spam", "(reply) /resetwarns")),
        Command("purge", "Delete all messages from replied message down to command.", "/purge | /del", "Group administrator", aliases=("del",), examples=("(reply) /purge", "(reply) /del")),
    ),
))

register(Page(
    key="greetings",
    title="Greetings",
    emoji="👋",
    order=8,
    access="admin",
    aliases=("welcome", "goodbye"),
    overview="Customize welcome and goodbye messages.",
    description="Toggle greetings, set custom text or media greetings, and reset to defaults in groups or PM.",
    commands=(
        Command("welcome", "Turn welcome or goodbye messages on/off.", "/welcome on|off | /goodbye on|off", "Group administrator (Group + PM)", aliases=("goodbye",), examples=("/welcome on", "/goodbye off")),
        Command("setwelcome", "Set custom welcome or goodbye text/media.", "/setwelcome <text|reply>", "Group administrator (Group + PM)", aliases=("setgoodbye",), examples=("/setwelcome Welcome {mention}!",)),
        Command("cleanwelcome", "Reset custom welcome or goodbye message.", "/cleanwelcome | /cleangoodbye", "Group administrator (Group + PM)", aliases=("cleangoodbye",), examples=("/cleanwelcome",)),
    ),
))

register(Page(
    key="notes_filters",
    title="Notes, Filters & Backup",
    emoji="📝",
    order=9,
    access="admin",
    aliases=("notes", "filters", "backup"),
    overview="Save notes, auto-filters, and JSON settings backups.",
    description="Manage group notes, keyword auto-replies, and full JSON settings backup/restore.",
    commands=(
        Command("save", "Save or delete a group note.", "/save <name> (reply) | /clear <name>", "Group administrator (Group + PM)", aliases=("clear",), examples=("(reply) /save rules", "/clear rules")),
        Command("filter", "Add or remove a keyword auto-reply filter.", "/filter <word> (reply) | /stop <word>", "Group administrator (Group + PM)", aliases=("stop",), examples=("(reply) /filter hello", "/stop hello")),
        Command("backup", "Export or restore group settings backup.", "/backup | /restore (reply to json)", "Group administrator", aliases=("restore",), examples=("/backup",)),
    ),
))

register(Page(
    key="federation",
    title="Federations",
    emoji="🌐",
    order=10,
    access="admin",
    aliases=("fed", "fban"),
    overview="Share bans across linked groups via federations.",
    description="Create a federation, link multiple groups, and ban spammers across all linked chats at once.",
    commands=(
        Command("newfed", "Create or delete a federation.", "/newfed <name> | /delfed <fed_id>", "Federation owner", aliases=("delfed",), examples=("/newfed MyFed",)),
        Command("joinfed", "Connect or disconnect a group from a federation.", "/joinfed <fed_id> | /leavefed", "Group owner", aliases=("leavefed",), examples=("/joinfed <id>",)),
        Command("fban", "Ban or unban a user across all groups in the federation.", "/fban <user> [reason] | /unfban <user>", "Federation admin", aliases=("unfban",), examples=("/fban @spammer",)),
        Command("fpromote", "Manage federation admins.", "/fpromote <user> | /fdemote <user> | /fadmins", "Federation owner", aliases=("fdemote", "fadmins"), examples=("/fadmins",)),
    ),
))

# ------------------------------------------------------------------
# BOT ADMIN PAGE (access="bot_admin" — visible ONLY to ADMINS)
# ------------------------------------------------------------------

register(Page(
    key="botadmin",
    title="Bot Admin",
    emoji="🔐",
    order=11,
    access="bot_admin",
    aliases=("gban", "gmute", "owner", "broadcast"),
    overview="Global bot owner controls.",
    description="Bot-wide global bans/mutes, broadcasting, global bot cleanup, and leaving chats.",
    commands=(
        Command("gban", "Globally ban or unban a user across all registered groups.", "/gban <user> [reason] | /ungban <user>", "Bot admin", aliases=("ungban",), examples=("/gban @spammer",)),
        Command("gmute", "Globally mute or unmute a user across all groups.", "/gmute <user> [reason] | /gunmute <user>", "Bot admin", aliases=("gunmute",), examples=("/gmute @spammer",)),
        Command("removeallbots", "Remove other bots from every registered group.", "/removeallbots confirm", "Bot admin (PM)", examples=("/removeallbots confirm",)),
        Command("broadcast", "Broadcast a replied message or send a message to a chat.", "/broadcast (reply) | /send", "Bot admin", aliases=("send",), examples=("(reply) /broadcast",)),
        Command("users", "View total bot users or make the bot leave a chat.", "/users | /leave [chat_id]", "Bot admin", aliases=("leave",), examples=("/users", "/leave")),
    ),
))
