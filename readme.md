# PeopleFinder (pypeoplefinder)

![finder_icon](./resources/finder_256x256.ico)
![finder_ui](./resources/finder_ui.png)

`PeopleFinder` (pypeoplefinder) is a Python-based desktop utility, designed as a lightweight, floating search bar for quickly looking up corporate contacts synced from **Outlook Global Address List (GAL)**. It runs in the system tray, supports hotkey-like instant search, and includes a handy "secret" feature to check today's door-access record (clock-in/clock-out times).

---

## Features

| Feature | Description |
|---------|-------------|
| 🔍 **Floating Search Bar** | Press a hotkey / click tray icon to instantly search contacts by name, email, department, location, or group. |
| 🔄 **Outlook GAL Sync** | One-click sync downloads all Exchange users (EX type) from the Global Address List, including all SMTP proxy addresses. |
| 📦 **Encrypted Local Storage** | Contacts are stored locally as `contacts.json.enc` (repeating-key XOR + Base64) for offline access. |
| ⚡ **Fast Vectorized Search** | Uses **pandas** for sub-millisecond full-text search across all fields. |
| 🌗 **Adjustable Opacity** | Tray menu lets you set window opacity (100% / 80% / 50% / 20%). |
| 📦 **Single-File Executable** | Packaged with **PyInstaller** (`--onefile --noconsole`) for zero-dependency deployment. |

---

## Project Structure

```
pypeoplefinder/
├── main.py                  # Application entry point, tray icon, sync logic
├── finder_ui.py             # Floating search bar UI (FinderBar)
├── contact_store.py         # Encrypted contact storage + pandas search
├── outlook_sync.py          # Outlook GAL synchronization (win32com)
├── time_sync.py             # Door-access record fetch (HTTP + SSPI auth)
├── config.py                # Constants, paths, theme, encryption key
├── resources/
│   ├── finder_256x256.ico   # Application icon
│   └── finder_ui.png        # Application UI
├── build_exe.bat            # Windows build script (PyInstaller)
└── requirements.txt         # Python dependencies
```

---

## Prerequisites & Installation

### 1. Python Environment

- **Python 3.10+** recommended (tested on 3.10 / 3.11 / 3.12)
- Windows only (depends on `pywin32`, `win32com`, SSPI authentication)

### 2. Create & Activate Virtual Environment

```cmd
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install Dependencies

```cmd
pip install -r requirements.txt
```

Key dependencies:
- `PyQt6` — GUI framework
- `pandas` — Fast in-memory search
- `pywin32` / `pypiwin32` — Outlook COM automation
- `requests-negotiate-sspi` — Windows Integrated Authentication for internal report server
- `pyinstaller` — Executable packaging

---

## Usage

### Running from Source

```cmd
python main.py
```

- The app starts minimized to the **system tray** (📇 icon).
- **Left-click** the tray icon → shows the floating search bar at the top-right of the current screen.
- **Right-click** the tray icon → context menu:
  - `🔍 開啟搜尋列` — Show search bar
  - `🔄 同步通訊錄` — Manual sync from Outlook GAL
  - `🌗 透明度` — Adjust window opacity
  - `❌ 結束` — Quit application

### Searching Contacts

1. Open the search bar (tray click or hotkey if configured).
2. Type any part of: **Name, Email, Department, Location, Group**.
3. Results appear instantly (max 100). Use ↑/↓ to navigate, **Enter** to select/copy.

### First Run / Sync

On first launch, if no local contact data exists, an **auto-sync** dialog appears.  
You can also manually trigger sync anytime via the tray menu → `🔄 同步通訊錄`.

Sync process:
1. Connects to Outlook via MAPI.
2. Locates the **Global Address List** (Global / 全域).
3. Iterates all `EX` (Exchange) users, extracting:
   - Name, Primary SMTP, Department, OfficeLocation
   - All proxy SMTP addresses
   - Auto-classified **Group** (業務發展中心 / 研發中心 / 財務行政中心 / 營運管理中心 / 總經理 / 其他)

---

## Building Standalone Executable (.exe)

### Method: Automated Build via Batch Script

```cmd
build_exe.bat
```

What it does:
1. Cleans previous `dist/`, `build/`, `*.spec`.
2. Runs **PyInstaller** with:
   - `--onefile` — Single executable
   - `--noconsole` — No terminal window (GUI only)
   - `--icon=resources/finder_256x256.ico`
   - Embeds `resources/finder_256x256.ico`
   - Includes necessary `win32com` hidden imports
   - Excludes heavy unused modules (`tzdata`, `tkinter`, `matplotlib`, `scipy`, `unittest`)
3. Output: `dist\PeopleFinder.exe` (~50–60 MB)

### Manual PyInstaller Command

```cmd
pyinstaller ^
    --onefile ^
    --noconsole ^
    --icon=resources/finder_256x256.ico ^
    --add-data "resources/finder_256x256.ico;resources" ^
    --name PeopleFinder ^
    --hidden-import=win32com ^
    --hidden-import=win32com.client ^
    --hidden-import=pythoncom ^
    --exclude-module=tzdata ^
    --exclude-module=tkinter ^
    --exclude-module=unittest ^
    --exclude-module=matplotlib ^
    --exclude-module=scipy ^
    main.py
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `Outlook 連線失敗` | Ensure Outlook desktop app is installed, running, and logged in. |
| `找不到全域通訊清單` | Verify your Exchange account has a GAL; the script matches "Global" or "全域" in the address list name. |
| `SSPI auth failed` (door-access) | Requires domain-joined Windows; `requests-negotiate-sspi` must be installed. |
| `ModuleNotFoundError: win32com` | Run `pip install pywin32` then `python -m pywin32_postinstall` |
| Executable too large / slow | Check `--exclude-module` list; remove unused deps from `requirements.txt`. |

---

## License

This project is for internal use.