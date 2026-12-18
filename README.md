<div align="center">

# 🕷️ SPIDEY × ROBOT `v3.0` 🤖

<p>
  <img src="https://i.ibb.co/chHyNh7m/IMG-20251002-111708-471.jpg" alt="Spidey Robot v3.0" width="100%" style="max-width: 680px; border-radius: 14px;" />
</p>

### *All-in-One Telegram Automation, Anti-Spam & Group Management Bot — V3.0*

<p>
  <a href="https://t.me/SPIDER_MAN_GAMING_bot"><img src="https://img.shields.io/badge/Telegram-Live%20Bot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white" alt="Live Bot" /></a>
  <a href="https://github.com/Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT/releases/latest"><img src="https://img.shields.io/github/v/release/Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT?style=for-the-badge&logo=github&color=8A2BE2" alt="Latest Release" /></a>
  <a href="https://python.org"><img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.9+" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-2EA043?style=for-the-badge" alt="MIT License" /></a>
</p>

<p>
  <a href="#-whats-new-in-v30"><b>What's New</b></a> •
  <a href="#-commands-guide"><b>Commands</b></a> •
  <a href="#-quick-deployment"><b>Deploy</b></a> •
  <a href="#%EF%B8%8F-configuration"><b>Config</b></a> •
  <a href="https://telegram.me/spideyofficial_777"><b>Support</b></a> •
  <a href="https://t.me/+QVmLP_hlHNw3M2I1"><b>Updates</b></a>
</p>

<!-- AUTOMATED METADATA – updated by .github/workflows/readme-update.yml and monthly-maintenance.yml, do not edit by hand -->
| 📅 Updated | 🏷️ Version | 📆 Release | ⭐ Stars | 🍴 Forks |
|:-:|:-:|:-:|:-:|:-:|
| <!-- LAST_UPDATED -->December 18, 2026<!-- END_LAST_UPDATED --> | <!-- LATEST_VERSION -->v3.0.1<!-- END_LATEST_VERSION --> | <!-- LAST_RELEASE_DATE -->2026-12-18<!-- END_LAST_RELEASE_DATE --> | <!-- REPO_STARS -->17<!-- END_REPO_STARS --> | <!-- REPO_FORKS -->12<!-- END_REPO_FORKS --> |

</div>

---

## 🌟 About Spidey Robot V3.0

**Spidey Robot V3.0** is an open-source, MongoDB-backed Telegram automation and group management bot built for **instant join-request approval**, **multi-channel force subscribe**, **multi-layer anti-spam defense**, **interactive moderation**, **federations**, **JSON backups**, and **private-chat group control**. Designed to stay fast and persistent across restarts on Render, Koyeb, Bot Hosting, or any VPS.

---

## 🆕 What's New in V3.0

> Built to stop modern automated spammers, recreated accounts, and mass raids — with zero clutter in your chat.

- **🧬 Cross-Account Spam Fingerprinting (`/spamfp`)** — Fuzzy-matches normalized spam across deleted & recreated accounts on their first message (`ban`, `mute`, or silent `shadowmute`).
- **👻 Silent Shadow-Mute Trap (`/shadowmute`, `/smute`)** — Silently restricts spammers with zero public alerts so automated bots never know they were caught.
- **🛡️ New-Account Heuristic Risk Scoring (`/accountrisk`, `/riskcheck`)** — Scores newly joined accounts (new ID cutoff, missing photo/username, profile signals) and auto-mutes/bans high-risk joins.
- **🤖 Automation & Cadence Guard (`/autoguard`)** — Catches userbots via join-to-message delay trap, rapid duplicate spam, and fixed-interval robotic cadence detection.
- **🚫 Per-Group `@username` Mention Blocker (`/usernameguard`)** — Manual on/off per group to block scam `@username` mentions in new, edited, and captioned messages with an allowlist.
- **🧹 Guard Alert Auto-Delete + Live Buttons (`/alertclean`)** — Auto-deletes guard alerts after `30m` by default (persisted in MongoDB across restarts) with live inline buttons (`1m | 5m | 15m | 30m | 1h | OFF`).
- **🚨 Interactive Report Action Desk (`/report` / `@admin`)** — Sends an admin-only report card with live **`Delete`**, **`Mute 1h`**, **`Ban`**, and **`Dismiss`** buttons.
- **👻 Deleted Accounts Cleanup (`/deletedlist`, `/removedeleted`)** — Scans and removes Telegram Deleted Accounts (zombies) safely with FloodWait handling.
- **🚧 Anti-Raid & Lockdown (`/antiraid`, `/raidmode`)** — Auto-detects mass join floods and locks down the group.
- **🔗 Always-On Link Guard & Content Locks (`/lock`, `/unlock`)** — Blocks URLs, bare domains, `text_link` hyperlinks, inline URL buttons, and zero-width tricks (links locked by default).
- **🔞 Adult Word & SafeSearch Image Guard (`/adultword`, `/strikes`)** — Escalating strikes for adult text plus optional Google Cloud Vision SafeSearch image filtering.
- **🤖 Bot Cleanup (`/botlist`, `/removebots`, `/removeallbots`)** — Audit and remove unwanted bots from a group or across all registered groups.
- **🌐 Federations & Global Moderation (`/newfed`, `/fban`, `/gban`, `/gmute`)** — Share bans across linked groups or enforce bot-wide bans/mutes.
- **💾 JSON Group Backup & Restore (`/backup`, `/restore`)** — Export and restore group settings, locks, filters, notes, and blacklists.
- **📱 PM Control + `/mygroups` & Anonymous Admin Support** — Pin an active group in PM and run admin commands seamlessly even as an anonymous group admin.
- **💡 Interactive Role-Gated `/help`** — Paginated button menu with command search; admin and bot-owner pages stay hidden from regular members.

---

## 🎮 Commands Guide

> Tap any category below to expand — formatted cleanly for both mobile and desktop screens.

<details open>
<summary><b>👥 Public Commands (Everyone)</b></summary>

| Command | Action |
|---------|--------|
| `/start` | Start the bot and view the welcome menu |
| `/help [cmd]` | Open interactive role-gated help or jump to a command |
| `/info [target]` | View Telegram user profile info |
| `/report` / `@admin` | Reply to open the Interactive Report Action Desk |
| `/warnings`, `/notes`, `/get` | Check warnings and retrieve saved notes |
| `/filters`, `/locks`, `/blacklists` | View active filters, locks, and blacklisted words |
| `/adultwords`, `/greetingsettings`, `/finfo` | View adult list, greeting settings, and federation info |

</details>

<details>
<summary><b>🛡️ Anti-Spam, Guards & Cleanup (Group Admin — Group + PM)</b></summary>

| Command | Action |
|---------|--------|
| `/mygroups` | List manageable groups & switch active group in PM |
| `/spamfp` | Cross-account fuzzy spam fingerprinting (`on\|off\|add\|del\|list\|threshold\|action\|status`) |
| `/shadowmute` (`/smute`) | Silently mute a spammer (`/unshadowmute`, `/shadowmutes`) |
| `/accountrisk` | New-account risk scoring (`/riskcheck <user>`) |
| `/autoguard` | Join-trap, repeat spam, and robotic cadence guard |
| `/usernameguard` | Per-group `@username` blocker (`/nousername`, `/blockusername`) |
| `/alertclean` | Auto-delete guard alerts with live buttons (`/cleanalerts`) |
| `/deletedlist`, `/removedeleted` | Scan & remove deleted accounts (`/zombies`, `/removezombies`) |
| `/antiflood <0\|3-20>` | Configure anti-flood protection |
| `/blacklist`, `/unblacklist` | Add or remove blacklisted words/phrases |

</details>

<details>
<summary><b>🔨 Moderation, Locks, Raid, Backup & Federations (Group Admin)</b></summary>

| Command | Action |
|---------|--------|
| `/ban`, `/tban`, `/unban`, `/kick` | Permanent/timed ban and kick controls |
| `/mute`, `/tmute`, `/unmute` | Permanent/timed mute controls |
| `/warn`, `/unwarn`, `/resetwarns` | Manage member warnings |
| `/purge`, `/del` | Bulk or single message deletion |
| `/lock`, `/unlock` | Lock/unlock links, media, stickers, forwards, polls, etc. |
| `/antiraid`, `/raidmode` | Auto raid detection and manual lockdown |
| `/adultword`, `/strikes`, `/resetstrikes` | Adult content filter and strike controls |
| `/botlist`, `/removebots` | List or kick other bots in the group |
| `/welcome`, `/goodbye`, `/setwelcome`, `/setgoodbye` | Greeting toggles and custom text/media |
| `/cleanwelcome`, `/cleangoodbye` | Reset welcome/goodbye to default |
| `/save`, `/clear`, `/filter`, `/stop` | Manage group notes and keyword filters |
| `/backup`, `/restore` | Export or restore JSON group backup |
| `/newfed`, `/delfed`, `/joinfed`, `/leavefed` | Create/manage federations |
| `/fban`, `/unfban`, `/fpromote`, `/fdemote`, `/fadmins` | Federation bans and federation admin controls |

</details>

<details>
<summary><b>🔐 Bot Admin Commands (<code>ADMINS</code> Only)</b></summary>

| Command | Action |
|---------|--------|
| `/gban`, `/ungban` | Global ban/unban across all registered groups |
| `/gmute`, `/gunmute` | Global mute/unmute across all registered groups |
| `/removeallbots confirm` | Remove other bots from every registered group |
| `/users`, `/broadcast`, `/send`, `/leave` | Bot analytics, broadcasting, direct send, and leave chat |

</details>

---

## 🚀 Quick Deployment

<div align="center">

<p>
  <a href="https://render.com/deploy?repo=https://github.com/Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT"><img src="https://render.com/images/deploy-to-render-button.svg" alt="Deploy to Render" height="40" /></a>
  &nbsp;
  <a href="https://app.koyeb.com/deploy?type=git&repository=github.com/spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT&branch=main&name=spidey-bot"><img src="https://www.koyeb.com/static/images/deploy/button.svg" alt="Deploy to Koyeb" height="40" /></a>
  &nbsp;
  <a href="https://bot-hosting.net/panel/"><img src="https://img.shields.io/badge/Deploy%20to-Bot%20Hosting-5865F2?style=for-the-badge&logo=discord&logoColor=white" alt="Deploy to Bot Hosting" height="40" /></a>
</p>

</div>

<details>
<summary><b>🖥️ VPS / Local / Termux Deployment</b></summary>

```bash
git clone https://github.com/Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT.git
cd SPIDEY-AUTO-REQUEST-ACCEPT-BOT
pip3 install -r requirements.txt
python3 bot.py
```

</details>

---

## ⚙️ Configuration

Set these variables in your host environment or `configs.py` ([view all options](https://github.com/Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT/blob/main/configs.py)):

| Variable | Details |
|----------|---------|
| `API_ID` *(Required)* | Telegram API ID from [my.telegram.org](https://my.telegram.org) |
| `API_HASH` *(Required)* | Telegram API Hash from [my.telegram.org](https://my.telegram.org) |
| `BOT_TOKEN` *(Required)* | Bot token from [@BotFather](https://t.me/BotFather) |
| `ADMINS` *(Required)* | Space-separated bot admin user IDs (e.g. `12345678 87654321`) |
| `LOG_CHANNEL` *(Required)* | Private channel ID for logs (include `-100...`) |
| `CHANNEL_IDS` *(Required)* | Space-separated force-subscribe channel IDs |
| `DATABASE_URI` *(Required)* | MongoDB connection URI |
| `GOOGLE_VISION_API_KEY` *(Optional)* | Enables SafeSearch adult image filtering in `adultguard` |

---

## 🛠️ Tech Stack

<div align="center">

<p>
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Pyrofork%20%2F%20Pyrogram-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white" alt="Pyrofork" />
  <img src="https://img.shields.io/badge/MongoDB-47A248?style=for-the-badge&logo=mongodb&logoColor=white" alt="MongoDB" />
  <img src="https://img.shields.io/badge/aiohttp-2C5BB4?style=for-the-badge&logo=aiohttp&logoColor=white" alt="aiohttp" />
</p>

</div>

---

## 🤝 Contributing & Community

<div align="center">

<p>
  <a href="https://telegram.me/spideyofficial_777"><img src="https://img.shields.io/badge/Support%20Group-Join-26A5E4?style=for-the-badge&logo=telegram&logoColor=white" alt="Support Group" /></a>
  &nbsp;
  <a href="https://t.me/+QVmLP_hlHNw3M2I1"><img src="https://img.shields.io/badge/Updates%20Channel-Subscribe-0088CC?style=for-the-badge&logo=telegram&logoColor=white" alt="Updates Channel" /></a>
</p>

</div>

1. 🍴 Fork the repository
2. 🌿 Create a feature branch (`git checkout -b feat/your-feature`)
3. 💾 Commit with Conventional Commits (`git commit -m "feat: add your feature"`)
4. 📤 Push (`git push origin feat/your-feature`) and open a Pull Request

---

## ⭐ Star History & Credits

<div align="center">

<p>
  <a href="https://star-history.com/#Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT&Date">
    <img src="https://api.star-history.com/svg?repos=Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT&type=Date" alt="Star History Chart" width="100%" style="max-width: 640px;" />
  </a>
</p>

### **Created with 💖 by [🕷️ Spidey](https://github.com/Spideyofficial777)**

*Thanks to all [contributors](https://github.com/Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT/graphs/contributors) • Licensed under [MIT](LICENSE)*

**© 2026 Spidey Official • [⬆ Back to Top](#-spidey--robot-v30-)**

</div>
