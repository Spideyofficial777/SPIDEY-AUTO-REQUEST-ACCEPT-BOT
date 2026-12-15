<div align="center">

# 🕷️ SPIDEY × ROBOT 🤖

<img src="https://i.ibb.co/chHyNh7m/IMG-20251002-111708-471.jpg" alt="Spidey Robot" width="600"/>

### *Advanced Telegram Automation, Anti-Spam & Group Management Bot*

[![Telegram](https://img.shields.io/badge/Telegram-Bot-blue?style=for-the-badge&logo=telegram)](https://t.me/SPIDER_MAN_GAMING_bot)
[![Python](https://img.shields.io/badge/Python-3.9+-yellow?style=for-the-badge&logo=python)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge&logo=github)](LICENSE)
[![Release](https://img.shields.io/github/v/release/Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT?style=for-the-badge&logo=github)](https://github.com/Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT/releases/latest)

**[🚀 Live Bot](https://t.me/SPIDER_MAN_GAMING_bot)** • **[💬 Support Group](https://telegram.me/spideyofficial_777)** • **[📢 Updates Channel](https://t.me/+QVmLP_hlHNw3M2I1)**

---

<!-- AUTOMATED METADATA – updated by .github/workflows/readme-update.yml and monthly-maintenance.yml, do not edit by hand -->
| 📅 Last Updated | 🏷️ Latest Version | 📆 Last Release | ⭐ Stars | 🍴 Forks |
|:-:|:-:|:-:|:-:|:-:|
| <!-- LAST_UPDATED -->December 01, 2026<!-- END_LAST_UPDATED --> | <!-- LATEST_VERSION -->v2.2.1<!-- END_LATEST_VERSION --> | <!-- LAST_RELEASE_DATE -->2026-07-12<!-- END_LAST_RELEASE_DATE --> | <!-- REPO_STARS -->16<!-- END_REPO_STARS --> | <!-- REPO_FORKS -->7<!-- END_REPO_FORKS --> |

</div>

## 🌟 Why Choose Spidey Robot?

Spidey Robot is an **all-in-one, open-source Telegram automation and group management bot** built for instant join-request approval, multi-channel force subscription, enterprise-grade anti-spam defense, interactive moderation, federations, backups, and private-chat group administration. Every group's settings, guards, and registry are backed by MongoDB so nothing is lost across restarts or redeployments.

---

## 🆕 Highlights & New Features

- **Cross-Account Spam Fingerprinting (`/spamfp`)** — Fuzzy-matches normalized spam across deleted & recreated accounts on their first message (`ban`, `mute`, or silent `shadowmute`).
- **Silent Shadow-Mute Trap (`/shadowmute`, `/smute`)** — Silently restricts spammers with zero public alerts so automated bots don't get tipped off to recreate accounts.
- **New-Account Heuristic Risk Scoring (`/accountrisk`, `/riskcheck`)** — Scores newly joined accounts (new ID cutoff, missing photo/username, profile signals) and auto-mutes/bans high-risk joins.
- **Automation & Cadence Guard (`/autoguard`)** — Catches userbots via join-to-message delay trap, rapid duplicate spam, and fixed-interval robotic cadence detection.
- **Per-Group `@username` Mention Blocker (`/usernameguard`)** — Manual on/off per group to block scam `@username` mentions in new, edited, and captioned messages with an allowlist.
- **Guard Alert Auto-Delete with Live Buttons (`/alertclean`)** — Automatically deletes guard alerts after 30m by default (persisted in MongoDB across restarts) with live inline buttons (`1m | 5m | 15m | 30m | 1h | OFF`).
- **Interactive Report Action Desk (`/report` / `@admin`)** — Sends an admin-only report card with live **`Delete`**, **`Mute 1h`**, **`Ban`**, and **`Dismiss`** buttons.
- **Deleted Accounts Cleanup (`/deletedlist`, `/removedeleted`)** — Scans and removes Telegram Deleted Accounts (zombies) safely with FloodWait handling.
- **Anti-Raid & Lockdown (`/antiraid`, `/raidmode`)** — Auto-detects mass join floods and locks down the group.
- **Always-On Link Guard & Content Locks (`/lock`, `/unlock`)** — Blocks URLs, bare domains, hidden `text_link` entities, inline URL buttons, and zero-width obfuscated links (links locked by default).
- **Adult Word & SafeSearch Image Guard (`/adultword`, `/strikes`)** — Escalating strikes for adult text and optional Google Cloud Vision SafeSearch image checks.
- **Bot Cleanup (`/botlist`, `/removebots`, `/removeallbots`)** — Audit and remove unwanted bots from a group or across all registered groups.
- **Federations & Global Moderation (`/newfed`, `/fban`, `/gban`, `/gmute`)** — Share bans across linked groups or enforce bot-wide bans/mutes.
- **JSON Group Backup & Restore (`/backup`, `/restore`)** — Export and restore group settings, locks, filters, notes, and blacklists.
- **Private Control + `/mygroups` & Anonymous Admin Support** — Pin an active group in PM and run admin commands seamlessly even as an anonymous group admin (`proveadmin` verification).
- **Interactive Role-Gated `/help`** — Paginated button menu with command search; admin and bot-owner sections stay hidden from regular members.

---

## ✨ Core Capabilities

### 🚀 **Automation & Join Requests**
- **⚡ Instant Auto Request Accept** — Approves chat join requests with zero delay.
- **🔄 Multi Force-Subscribe** — Enforce channel/group subscriptions before bot access with safe startup validation.
- **👋 Custom Welcome & Goodbye** — Text, media, templates, auto-delete, and customizable buttons.
- **📝 Notes & Auto-Filters** — Save reusable notes and keyword-triggered text/media/button replies.

### 🛡️ **Anti-Spam & Security**
- **🧬 Multi-Layer Anti-Spam** — `spamfp`, `shadowmute`, `accountrisk`, `autoguard`, `usernameguard`, `antiflood`, `blacklist`, `linkguard`, `antiraid`, and `adultguard`.
- **🧹 Persistent Alert Cleanup** — MongoDB-backed scheduler cleans up guard alerts automatically.
- **🎭 Role-Aware Access** — Separate permissions for regular members, group admins (including anonymous admins), federation admins, and bot owners.

---

## 🎮 Commands Overview

### 👥 **Everyone (Public Commands)**
| Command | Description |
|---------|-------------|
| `/start` | Start the bot and view the welcome menu |
| `/help [cmd\|category]` | Open the interactive role-gated help menu or jump to a command |
| `/info [reply\|@user\|id]` | View Telegram user profile information |
| `/report [reason]` / `@admin` | Reply to a message to open the Interactive Report Action Desk for admins |
| `/warnings`, `/notes`, `/get <name>`, `/filters`, `/locks`, `/blacklists`, `/adultwords`, `/greetingsettings`, `/finfo` | Read-only group info & rules |

### 🛡️ **Anti-Spam, Guards & Cleanup (Group Admin — Group + PM)**
| Command | Description |
|---------|-------------|
| `/mygroups` | List manageable groups and switch your active group in PM |
| `/spamfp on\|off\|add\|del\|list\|clear\|threshold\|action\|status` | Cross-account fuzzy spam fingerprinting |
| `/shadowmute` (`/smute`), `/unshadowmute`, `/shadowmutes` | Silent mute trap without public group alerts |
| `/accountrisk on\|off\|threshold\|action\|duration\|newid\|status` | New-account heuristic risk scoring |
| `/riskcheck <user>` | Inspect a user's risk score and signals |
| `/autoguard on\|off\|jointrap\|repeat\|cadence\|action\|status` | Join-trap, repeat spam, and cadence guard |
| `/usernameguard` (`/nousername`, `/blockusername`) | Per-group `@username` mention blocker + allowlist |
| `/alertclean` (`/cleanalerts`) `[5m\|30m\|1h\|on\|off]` | Configure guard alert auto-delete with live buttons |
| `/deletedlist` (`/zombies`), `/removedeleted` (`/removezombies`) | Scan and remove deleted accounts safely |
| `/antiflood <0\|3-20>` | Configure anti-flood protection |
| `/blacklist <word>`, `/unblacklist <word>` | Manage blacklisted words/phrases |

### 🔨 **Moderation, Locks, Raid, Backup & Federations (Group Admin)**
| Command | Description |
|---------|-------------|
| `/ban`, `/tban`, `/unban`, `/kick`, `/mute`, `/tmute`, `/unmute` | Standard & timed member moderation |
| `/warn`, `/unwarn`, `/resetwarns`, `/purge`, `/del` | Warning system and message cleanup |
| `/lock <type>`, `/unlock <type>` | Lock/unlock links, media, stickers, forwards, polls, etc. |
| `/antiraid`, `/raidmode` | Automatic raid detection & manual lockdown |
| `/adultword add\|del <word>`, `/strikes`, `/resetstrikes` | Adult content filter and strike management |
| `/botlist`, `/removebots` | List or kick other bots in the group |
| `/welcome`, `/goodbye`, `/setwelcome`, `/setgoodbye`, `/cleanwelcome`, `/cleangoodbye` | Greeting controls |
| `/save`, `/clear`, `/filter`, `/stop`, `/backup`, `/restore` | Notes, filters, and JSON config backup/restore |
| `/newfed`, `/delfed`, `/joinfed`, `/leavefed`, `/fban`, `/unfban`, `/fpromote`, `/fdemote`, `/fadmins` | Federation management |

### 🔐 **Bot Admin Commands (`ADMINS` only)**
| Command | Description |
|---------|-------------|
| `/gban`, `/ungban`, `/gmute`, `/gunmute` | Global ban/mute across all registered groups |
| `/removeallbots confirm` | Remove other bots from every registered group |
| `/users`, `/broadcast`, `/send`, `/leave` | Bot statistics, broadcasting, and chat management |

---

## 🚀 Quick Deployment

### 📦 **Deploy to Bot Hosting**

<div align="center">

[![Deploy to Bot Hosting](https://envs.sh/lB6.jpg)](https://bot-hosting.net/panel/)

</div>

### ☁️ **Deploy to Koyeb**

<div align="center">

[![Deploy to Koyeb](https://www.koyeb.com/static/images/deploy/button.svg)](https://app.koyeb.com/deploy?type=git&repository=github.com/spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT&branch=main&name=spidey-bot)

</div>

### ☁️ **Deploy to Render**

<div align="center">

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT)

</div>

### 🖥️ **VPS / Local Deployment**

```bash
# Clone the repository
git clone https://github.com/Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT.git
cd SPIDEY-AUTO-REQUEST-ACCEPT-BOT

# Install dependencies
pip3 install -r requirements.txt

# Configure your environment variables in configs.py (or .env)
# Then start the bot
python3 bot.py
```

---

## ⚙️ Configuration Variables

Configure in `configs.py` or via environment variables:

| Variable | Description | Required |
|----------|-------------|----------|
| `API_ID` | Your Telegram API ID from [my.telegram.org](https://my.telegram.org) | ✅ Yes |
| `API_HASH` | Your Telegram API Hash from [my.telegram.org](https://my.telegram.org) | ✅ Yes |
| `BOT_TOKEN` | Bot token from [@BotFather](https://t.me/BotFather) | ✅ Yes |
| `ADMINS` | Admin user IDs (space-separated) e.g., `12345678 87654321` | ✅ Yes |
| `LOG_CHANNEL` | Private channel ID for logging (include `-` sign) | ✅ Yes |
| `CHANNEL_IDS` | Force subscribe channel IDs (space-separated) | ✅ Yes |
| `DATABASE_URI` | MongoDB connection URI for data persistence | ✅ Yes |
| `GOOGLE_VISION_API_KEY` | Optional Google Cloud Vision API key for SafeSearch adult image filtering | ➖ Optional |

📝 **[View All Configuration Options →](https://github.com/Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT/blob/main/configs.py)**

---

## 🛠️ Tech Stack

<div align="center">

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-47A248?style=for-the-badge&logo=mongodb&logoColor=white)
![Pyrogram](https://img.shields.io/badge/Pyrogram-3776AB?style=for-the-badge&logo=telegram&logoColor=white)

</div>

---

## 🤝 Contributing

We welcome contributions! Here's how you can help:

1. 🍴 Fork the repository
2. 🌿 Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. 💾 Commit your changes (`git commit -m "feat: add AmazingFeature"`)
4. 📤 Push to the branch (`git push origin feature/AmazingFeature`)
5. 🎉 Open a Pull Request

---

## 🆘 Support & Community

<div align="center">

**Need help? Join our community!**

[![Support Group](https://img.shields.io/badge/Support_Group-Join-blue?style=for-the-badge&logo=telegram)](https://telegram.me/spideyofficial_777)
[![Updates Channel](https://img.shields.io/badge/Updates_Channel-Subscribe-blue?style=for-the-badge&logo=telegram)](https://t.me/+QVmLP_hlHNw3M2I1)

</div>

---

## 🏆 Credits & Acknowledgments

<div align="center">

### **Created with 💖 by**

**[🕷️ Spidey](https://github.com/Spideyofficial777)**

*Special thanks to all [contributors](https://github.com/Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT/graphs/contributors) who helped make Spidey Robot powerful and useful!*

</div>

---

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## ⭐ Star History

<div align="center">

**If you find this project useful, please consider giving it a ⭐!**

[![Star History Chart](https://api.star-history.com/svg?repos=Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT&type=Date)](https://star-history.com/#Spideyofficial777/SPIDEY-AUTO-REQUEST-ACCEPT-BOT&Date)

</div>

---

<div align="center">

### 🕷️ **Built with Power. Designed for Excellence.** 🤖

**© 2026 Spidey official. All Rights Reserved.**

*Making Telegram bot management effortless, one request at a time.*

---

**[⬆ Back to Top](#-spidey--robot-)**

</div>
