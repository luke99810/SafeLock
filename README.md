[English](README.md) | [中文](README.zh.md)

# SafeLock — Non-Disruptive Screen Lock for Windows

> Conceal the display and suppress all input while background processes keep running.
> Unlock with a password. No session termination, no logout, no interruption.

---

## Application Scenarios

SafeLock addresses a specific operational requirement: the need to protect a
workstation's screen and input during **short, non-interactive absences**,
without terminating or suspending the active session. It obscures the display
behind a fullscreen overlay and suppresses every input device, while all
foreground and background processes continue to execute undisturbed.

**1 · Enterprise and research computing.** Organizations that execute
long-running computational workloads — large-language-model inference and
agentic workflows, deep-learning model training, and scientific simulation or
rendering — require continuous, uninterrupted runtime. Operators routinely step
away for meals, shift handovers, or off-duty periods, during which the
workstation's display and input devices must not remain exposed. Logging off or
shutting down would interrupt the workload, and a conventional session lock may
suspend display output that is still required for visual monitoring. SafeLock
provides a lightweight, non-disruptive mechanism for short-term privacy
protection: the display is replaced by an overlay that conceals the underlying
content and all input devices are suppressed, while the foreground workload
continues to run.

**2 · Academic and study environments.** Students and researchers working in
shared spaces — libraries, study rooms, laboratories, and open-plan offices —
routinely handle confidential or unpublished material such as research data,
draft manuscripts, source code, and personal records, which must not be visible
to passers-by. SafeLock enables one-click privacy protection for brief
departures without requiring the user to close applications or log out.

**3 · Shared and public workstations.** Kiosks, laboratory instrument
controllers, and continuously-running shared terminals can be temporarily
shielded from casual observation and interaction, preventing unauthorized
access or tampering during the operator's absence.

**4 · General short-absence privacy.** Any user who must briefly leave an
unlocked machine — to attend a meeting, retrieve a document, or take a break —
can activate SafeLock to secure the screen from both visual exposure and
physical input without disturbing the current session.

> **Display power management.** SafeLock conceals screen content and suppresses
> input, but does not modify the system's power policy. In scenarios where the
> display must remain continuously active (for example, visual monitoring of
> training progress), combine SafeLock with a display-sleep-prevention utility.

---

## Features

| Feature | Description |
|---------|-------------|
| Fullscreen Overlay | Covers the entire screen without switching user sessions; background tasks run normally |
| Input Blocking | Global low-level hooks block all mouse input and system keyboard shortcuts |
| Shortcut Shield | Blocks Win key, Alt+F4, Alt+Tab, Esc and other system shortcuts |
| Password Unlock | Only the correct password can dismiss the lock screen |
| System Tray | Runs in the system tray; right-click to lock, change password, or exit |
| Password Persistence | SHA-256 hashed storage in `%APPDATA%\SafeLock\config.json`, survives restarts **and reinstalls** |

---

## Configuration

Your password hash is stored at:

```
%APPDATA%\SafeLock\config.json
```

**Not** next to the program. This matters: when packaged with PyInstaller in
one-file mode, the program unpacks itself into a temporary folder
(`%TEMP%\_MEIxxxxx`) that Windows deletes on exit. A config written there
appears to persist for the rest of the session and is silently lost on the next
launch. Because the config lives outside the program folder:

- Reinstalling or upgrading keeps your password.
- Uninstalling keeps it too; delete that folder by hand if you want it gone.
- A corrupted config is **not** silently reset — the bad file is preserved as
  `config.json.bad-<timestamp>` and a warning reports that the password has
  reverted to `1234`, since a lock that quietly falls back to a well-known key
  is worse than no lock.

---

## Install

**Recommended — one-file installer:**

```
installer\output\SafeLock-Setup-1.1.0.exe
```

Built with Inno Setup. Rebuild it with:

```
"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" installer\SafeLock.iss
```

Silent install: `SafeLock-Setup-1.1.0.exe /VERYSILENT /TASKS=desktopicon`

**Alternative — script installer** (no Inno Setup needed):

```
installer\安装SafeLock.cmd          double-click
installer\安装SafeLock.cmd /S       silent, for scripted deployment
```

Installs to `%LOCALAPPDATA%\Programs\SafeLock`, creates Desktop and Start
Menu shortcuts, and registers an entry under Apps & features. No admin rights
needed, no system directories touched, nothing written to startup.

Uninstall from Apps & features, or run `卸载SafeLock.cmd` in the install folder.

---

## Quick Start

### Option 1: Run as Python script (for developers)

```bash
pip install pystray Pillow
python safe_lock.py
```

### Option 2: Run as EXE (recommended for daily use)

1. Right-click `dist/SafeLock.exe` > **Run as administrator**
2. The program starts in the system tray (bottom-right corner)

### Option 3: Package your own EXE

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name SafeLock safe_lock.py
```

> **Note:** Use Python 3.11+ for packaging. Python 3.10.0 has a known `dis`
> module bug that breaks PyInstaller.

---

## Usage

1. Launch the program (run as **administrator**).
2. A lock icon appears in the **system tray**.
3. **First run:** default password is `1234`; change it immediately.
4. Right-click the tray icon > **Lock Screen**.
5. The lock screen activates:
   - A fullscreen dark-blue overlay covers the screen.
   - Keyboard input is captured for password entry.
   - Mouse clicks are completely blocked.
   - Background programs (training, rendering, etc.) **continue running**.
6. Type your password and press **Enter** to unlock.

### Change Password

Right-click the tray icon > **Change Password**, then enter the current
password followed by the new password (twice).

### Manual Password Reset

If you forget your password, delete `config.json` next to the EXE/script; the
default password `1234` is restored on the next launch.

---

## File Structure

```
SafeLock/
├── safe_lock.py            # Main program
├── requirements.txt        # Python dependencies
├── run.bat                 # One-click launch script
├── build_exe.bat           # Package as EXE
├── SafeLock.spec           # PyInstaller configuration
├── logo.png                # Project logo
├── assets/
│   ├── icon.ico            # Tray / EXE icon
│   └── icon.png
├── installer/
│   ├── SafeLock.exe        # Portable build
│   ├── SafeLock.iss        # Inno Setup script
│   ├── 安装SafeLock.cmd     # Script installer
│   ├── 卸载SafeLock.cmd     # Script uninstaller
│   └── output/
│       └── SafeLock-Setup-1.1.0.exe   # One-file installer
├── config.json             # Password config (auto-generated, not committed)
└── README.md
```

---

## Important Notes

- **Administrator privileges required** — global keyboard hooks need elevated permissions.
- **Ctrl+Alt+Del** cannot be intercepted (Windows kernel-level security sequence).
- For emergency exit, use Task Manager to kill `SafeLock.exe`.
- For scenarios requiring the display to stay awake, pair with a
  "prevent sleep" tool (e.g., `caffeine`), as SafeLock does not alter power policy.

---

## Tech Stack

| Category | Technology | Role |
|----------|-----------|------|
| Language | Python 3.11+ | Core runtime |
| GUI | tkinter | Fullscreen lock screen UI |
| System Hook | ctypes + Win32 API (`SetWindowsHookEx`) | Global low-level keyboard & mouse interception |
| System Tray | pystray | System tray icon with context menu |
| Image | Pillow (PIL) | Generate tray icon programmatically |
| Security | hashlib (SHA-256) | Password hashing; plaintext never stored |
| Packaging | PyInstaller | Bundle into standalone `.exe` |
| Platform | Windows 10/11 | Win32 API dependent |

### Architecture

```
Main Thread: pystray icon event loop
     |
     v  (user clicks "Lock Screen")
Dedicated Thread: create tkinter Tk() root
     |
     |-- Entry widget (receives keyboard events directly)
     |-- SetWindowPos (HWND_TOPMOST) + periodic re-raise
     |-- force_focus timer (keeps Entry focused)
     |
     v
Global Hooks (installed on lock, removed on unlock):
  - WH_KEYBOARD_LL (id=13): blocks Win / Alt+F4 / Alt+Tab / Esc, passes others through
  - WH_MOUSE_LL  (id=14): blocks all mouse events
```

---

## License

Distributed under the MIT License. See [LICENSE](LICENSE) for details.

---

*Made by Lukeclaw*
