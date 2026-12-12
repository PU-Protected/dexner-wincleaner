# ⚡ Dexner Ultimate Tool

> A complete tool for repairing, cleaning, and optimizing Windows 10/11.

[![Version](https://img.shields.io/badge/version-v2.3-00d4ff?style=flat-square)](https://github.com/PU-Protected/dexner-wincleaner/releases)
[![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-blue?style=flat-square)]()
[![Python](https://img.shields.io/badge/python-3.10%2B-yellow?style=flat-square)]()

---

## 🚀 Features

### 📊 Dashboard
- Windows version and build
- Live CPU and RAM values
- Disk usage
- Quick actions: quick clean, network reset, performance boost

### 🧹 Deep Cleaner (9 tools)
TEMP files, Recycle Bin, Prefetch, DNS cache, thumbnail cache, Windows Update cache,
browser cache (Chrome, Edge, Brave, Firefox), restore point, restart Explorer.

### 📦 Debloat
- 30+ preinstalled apps
- Select all / deselect all
- Safe removal with PowerShell

### ⚡ Performance
High Performance power plan, telemetry off, SysMain off, Windows Search off,
animations off, Startup Manager, Game Mode, RAM test.

### 🎮 Gaming
- 12 tools: Game Mode, Game DVR off, Ultimate Performance, CPU at 100 %, HAGS,
  Power Throttling off, MMCSS and network priority, mouse acceleration off,
  Nagle off, visual effects at minimum, hibernation off, Xbox services off
- Status panel: power plan, Game Mode, HAGS, Game DVR
- Game boost: safe steps, waits for every step
- Restore gaming defaults

### 🧰 Windows tweaks (23)
One exe runs on Windows 10 and Windows 11. The page shows your version and build.
A tweak that belongs to one version only is marked and skipped on the other version.
All tweaks are safe and reversible with **Restore default values**.

Speed and privacy:
- telemetry, unneeded services, telemetry tasks, ads and tips,
  web search and Cortana, Copilot, Widgets and Chat, background apps,
  Delivery Optimization, Store updates, faster startup, NTFS tuning,
  Windows Error Reporting
- activity history and Timeline
- search highlights (Windows 11)
- faster menus, no Aero Shake
- shorter time to shut down services
- TCP tuning (auto-tuning and RSS, IPv6 stays on)
- fewer recent items in Start
- Fast Startup off

Safety:
- Autoplay and Autorun off
- Remote Assistance off
- no automatic restart from Windows Update

### 🌐 Network Tools (7 tools)
Flush DNS, reset Winsock, reset TCP/IP, renew IP, ping test, IP config, Wi-Fi profiles.

### 💻 System Info
CPU, RAM, GPU, disk, uptime, last boot.

### 👤 Profile + 👑 Admin panel
- Cloud login (Firebase Authentication)
- IP address, country, city, ISP
- Roles: owner, admin, consumer
- User management: ban, unban, delete, password reset
- Support tickets

### 🔄 Auto-updater
Checks GitHub releases and installs a new version.

### 🌍 Languages
CZ, SK, EN, RU, DE, PL.

---

## 📥 Download

**Latest version:** [Releases](https://github.com/PU-Protected/dexner-wincleaner/releases/latest)

Requirements:
- Windows 10 / 11 (64-bit)
- Python is not needed for the `.exe`
- Admin rights (the app asks for them)

---

## 🛠️ Run from source

```bash
pip install customtkinter requests packaging pillow
pip install firebase-admin        # only for the admin panel
copy firebase_config.example.json firebase_config.json
# open firebase_config.json and fill in your own Firebase project values
python wincleaner.py
```

`firebase_config.json` is not in this repository. Make your own file from the example.

### Admin panel (optional)

The admin panel needs a Firebase service account key:

```
%APPDATA%\DexnerUltimateTool\firebase_admin_key.json
```

Without this file the app runs normally, only the admin page is hidden.
The key is never bundled into the `.exe` and is ignored by git.

### Firestore rules

Support tickets use the Firestore REST API with the user's own ID token.
Publish `firestore.rules` in Firebase Console → Firestore Database → Rules.
The rules let a user read and write only their own tickets and give admins full access.

After you change the admin list, open the Admin page once. The app sets the
`admin` custom claim, which the rules use.

---

## 🏗️ Build the exe

```bash
python -m PyInstaller DexnerUltimateTool.spec --noconfirm --clean
```

The build reads `firebase_config.json` from the project folder. The
`firebase_admin_key.json` file is **not** packed into the exe on purpose.

---

## 🔒 Security

- No service account key in this repository and no key in the released exe.
- `firebase_config.json` and `firebase_admin_key.json` are ignored by git.
- Admin rights are checked by Firestore rules with a custom claim.
- If a key ever leaks, create a new key in Firebase Console and delete the old one.

---

## 📁 Project files

| File | Purpose |
|---|---|
| `wincleaner.py` | Main app and all pages |
| `login_window.py` | Login and register window |
| `auth.py` | Firebase Auth (REST) and session token |
| `ticket.py` | Tickets through Firestore REST |
| `admin.py` | Admin tools (service account, admin PC only) |
| `i18n.py` | Translations (6 languages) |
| `updater.py`, `update_window.py` | Auto-updater |
| `firestore.rules` | Firestore security rules |
| `firebase_config.example.json` | Template for local Firebase settings |
| `DexnerUltimateTool.spec` | PyInstaller build file |

---

# ⚡ Made with ❤️ by Dexner
