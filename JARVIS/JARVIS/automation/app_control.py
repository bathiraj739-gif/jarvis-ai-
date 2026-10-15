"""
JARVIS App Control — Full OS Application Discovery & Launch
============================================================
Finds and launches any installed application on Windows by:
1. Checking known hardcoded paths (fastest)
2. Searching Windows Registry (Install locations)
3. Searching common Program Files directories
4. Using Windows shell 'start' command as fallback
5. Using 'where' command to find executables in PATH

Also handles:
- XAMPP service control (Apache, MySQL)
- Windows built-in apps
- Volume, brightness, system controls
"""

import os
import subprocess
import logging
import time
import winreg
from pathlib import Path
from typing import Optional

logger = logging.getLogger("JARVIS.AppControl")

# ─── Hardcoded known paths (checked first for speed) ─────────────────────────
_KNOWN = {
    # Browsers
    "chrome": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Users\dhaya\AppData\Local\Google\Chrome\Application\chrome.exe",
    ],
    "google chrome": ["chrome"],   # alias
    "edge": [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ],
    "microsoft edge": ["edge"],
    "firefox": [
        r"C:\Program Files\Mozilla Firefox\firefox.exe",
        r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe",
    ],
    "brave": [
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"C:\Users\dhaya\AppData\Local\BraveSoftware\Brave-Browser\Application\brave.exe",
    ],

    # Development
    "vscode": [
        r"C:\Users\dhaya\AppData\Local\Programs\Microsoft VS Code\Code.exe",
        r"C:\Program Files\Microsoft VS Code\Code.exe",
    ],
    "vs code": ["vscode"],
    "visual studio code": ["vscode"],
    "pycharm": [
        r"C:\Program Files\JetBrains\PyCharm Community Edition 2024.1\bin\pycharm64.exe",
        r"C:\Program Files\JetBrains\PyCharm Professional Edition 2024.1\bin\pycharm64.exe",
    ],
    "intellij": [
        r"C:\Program Files\JetBrains\IntelliJ IDEA 2024.1\bin\idea64.exe",
    ],
    "android studio": [
        r"C:\Program Files\Android\Android Studio\bin\studio64.exe",
    ],
    "git bash": [
        r"C:\Program Files\Git\git-bash.exe",
    ],
    "postman": [
        r"C:\Users\dhaya\AppData\Local\Postman\Postman.exe",
    ],

    # XAMPP
    "xampp": [
        r"C:\xampp\xampp-control.exe",
        r"D:\xampp\xampp-control.exe",
        r"E:\xampp\xampp-control.exe",
    ],
    "xampp control": ["xampp"],

    # Database tools
    "mysql workbench": [
        r"C:\Program Files\MySQL\MySQL Workbench 8.0\MySQLWorkbench.exe",
    ],
    "dbeaver": [
        r"C:\Program Files\DBeaver\dbeaver.exe",
        r"C:\Users\dhaya\AppData\Local\DBeaver\dbeaver.exe",
    ],

    # Office
    "word": [
        r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE",
        r"C:\Program Files (x86)\Microsoft Office\root\Office16\WINWORD.EXE",
    ],
    "microsoft word": ["word"],
    "excel": [
        r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE",
        r"C:\Program Files (x86)\Microsoft Office\root\Office16\EXCEL.EXE",
    ],
    "powerpoint": [
        r"C:\Program Files\Microsoft Office\root\Office16\POWERPNT.EXE",
    ],
    "outlook": [
        r"C:\Program Files\Microsoft Office\root\Office16\OUTLOOK.EXE",
    ],
    "teams": [
        r"C:\Users\dhaya\AppData\Local\Microsoft\Teams\Update.exe",
        r"C:\Program Files\Microsoft\Teams\current\Teams.exe",
    ],

    # Media
    "spotify": [
        r"C:\Users\dhaya\AppData\Roaming\Spotify\Spotify.exe",
        r"C:\Users\dhaya\AppData\Local\Microsoft\WindowsApps\Spotify.exe",
    ],
    "vlc": [
        r"C:\Program Files\VideoLAN\VLC\vlc.exe",
        r"C:\Program Files (x86)\VideoLAN\VLC\vlc.exe",
    ],
    "media player": [
        r"C:\Program Files\Windows Media Player\wmplayer.exe",
    ],

    # Communication
    "discord": [
        r"C:\Users\dhaya\AppData\Roaming\discord\Discord.exe",
        r"C:\Users\dhaya\AppData\Local\discord\app-1.0.9168\Discord.exe",
    ],
    "telegram": [
        r"C:\Users\dhaya\AppData\Roaming\Telegram Desktop\Telegram.exe",
        r"C:\Users\dhaya\AppData\Local\Telegram Desktop\Telegram.exe",
    ],
    "zoom": [
        r"C:\Users\dhaya\AppData\Roaming\Zoom\bin\Zoom.exe",
    ],
    "whatsapp": [
        r"C:\Users\dhaya\AppData\Local\WhatsApp\WhatsApp.exe",
    ],

    # Windows Built-in
    "notepad": ["notepad.exe"],
    "calculator": ["calc.exe"],
    "paint": ["mspaint.exe"],
    "file explorer": ["explorer.exe"],
    "explorer": ["explorer.exe"],
    "this pc": ["explorer.exe"],
    "my computer": ["explorer.exe"],
    "task manager": ["taskmgr.exe"],
    "cmd": ["cmd.exe"],
    "command prompt": ["cmd.exe"],
    "terminal": ["wt.exe"],
    "windows terminal": ["wt.exe"],
    "powershell": ["powershell.exe"],
    "control panel": ["control.exe"],
    "settings": ["start ms-settings:"],
    "system info": ["msinfo32.exe"],
    "registry editor": ["regedit.exe"],
    "device manager": ["devmgmt.msc"],
    "disk management": ["diskmgmt.msc"],
    "services": ["services.msc"],
    "event viewer": ["eventvwr.msc"],
    "snipping tool": ["snippingtool.exe"],
    "screen recorder": ["start ms-screenclip:"],
    "magnifier": ["magnify.exe"],
    "on screen keyboard": ["osk.exe"],
    "character map": ["charmap.exe"],
    "wordpad": ["wordpad.exe"],
    "sticky notes": ["start ms-stickynotes:"],

    # Additional common apps & aliases
    "file manager": ["explorer.exe"],
    "files": ["explorer.exe"],
    "photos": ["start ms-photos:"],
    "clock": ["start ms-clock:"],
    "calendar": ["start outlookcal:"],
    "maps": ["start bingmaps:"],
    "store": ["start ms-windows-store:"],
    "microsoft store": ["start ms-windows-store:"],
    "xbox": ["start xbox:"],
    "weather": ["start bingweather:"],
    "camera": ["start microsoft.windows.camera:"],
    "alarms": ["start ms-clock:"],
    "mail": ["start outlookmail:"],

    # Social / Communication extras
    "instagram": ["start https://instagram.com"],
    "facebook": ["start https://facebook.com"],
    "twitter": ["start https://twitter.com"],
    "linkedin": ["start https://linkedin.com"],
    "reddit": ["start https://reddit.com"],
    "slack": [
        r"C:\Users\dhaya\AppData\Local\slack\slack.exe",
    ],
    "obs": [
        r"C:\Program Files\obs-studio\bin\64bit\obs64.exe",
    ],
    "obs studio": ["obs"],
    "notion": ["start https://notion.so"],
    "figma": ["start https://figma.com"],
    "canva": ["start https://canva.com"],
}


def _resolve_alias(name: str) -> list:
    """Resolve alias to real paths."""
    paths = _KNOWN.get(name, [])
    result = []
    for p in paths:
        if isinstance(p, str) and len(p.split()) == 1 and p in _KNOWN:
            result.extend(_KNOWN[p])  # resolve one level of alias
        else:
            result.append(p)
    return result


def _find_in_registry(app_name: str) -> Optional[str]:
    """Search Windows Registry for installed application path."""
    search = app_name.lower()
    reg_paths = [
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths",
        r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths",
    ]
    try:
        for reg_path in reg_paths:
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, reg_path)
                i = 0
                while True:
                    try:
                        subkey_name = winreg.EnumKey(key, i)
                        if search in subkey_name.lower():
                            subkey = winreg.OpenKey(key, subkey_name)
                            path, _ = winreg.QueryValueEx(subkey, "")
                            if os.path.exists(path):
                                logger.info(f"[REGISTRY] Found: {path}")
                                return path
                        i += 1
                    except OSError:
                        break
                winreg.CloseKey(key)
            except Exception:
                continue
    except Exception as e:
        logger.debug(f"Registry search failed: {e}")
    return None


def _find_in_programs(app_name: str) -> Optional[str]:
    """Search common Program Files directories for executable."""
    search = app_name.lower().replace(" ", "")
    search_dirs = [
        r"C:\Program Files",
        r"C:\Program Files (x86)",
        r"C:\Users\dhaya\AppData\Local\Programs",
        r"C:\Users\dhaya\AppData\Roaming",
        r"C:\Users\dhaya\AppData\Local",
    ]
    for base in search_dirs:
        if not os.path.exists(base):
            continue
        try:
            for item in os.listdir(base):
                if search in item.lower().replace(" ", ""):
                    full_dir = os.path.join(base, item)
                    if os.path.isdir(full_dir):
                        # Look for exe inside
                        for file in os.listdir(full_dir):
                            if file.endswith(".exe"):
                                exe_path = os.path.join(full_dir, file)
                                logger.info(f"[SCAN] Found: {exe_path}")
                                return exe_path
        except PermissionError:
            continue
    return None


def _find_in_path(app_name: str) -> Optional[str]:
    """Use 'where' command to find executable in system PATH."""
    try:
        # Try direct name
        result = subprocess.run(
            ["where", app_name.replace(" ", "")],
            capture_output=True, text=True, timeout=3
        )
        if result.returncode == 0:
            path = result.stdout.strip().split("\n")[0].strip()
            if path and os.path.exists(path):
                return path
        # Try with .exe
        result = subprocess.run(
            ["where", app_name.replace(" ", "") + ".exe"],
            capture_output=True, text=True, timeout=3
        )
        if result.returncode == 0:
            path = result.stdout.strip().split("\n")[0].strip()
            if path:
                return path
    except Exception:
        pass
    return None


def find_app(name: str) -> Optional[str]:
    """
    Find application executable by name.
    Returns executable path string or None if not found.
    """
    name_lower = name.lower().strip()

    # 1. Check hardcoded known paths
    paths = _resolve_alias(name_lower)
    for path in paths:
        if path.startswith("start "):
            return path  # shell command
        if os.path.exists(path):
            return path
        # If it's a built-in exe (no path separator), try running directly
        if os.sep not in path and "/" not in path:
            return path

    # 2. Windows Registry
    reg = _find_in_registry(name_lower)
    if reg:
        return reg

    # 3. Program Files scan
    scan = _find_in_programs(name_lower)
    if scan:
        return scan

    # 4. System PATH
    path_found = _find_in_path(name_lower)
    if path_found:
        return path_found

    return None


def launch(app_name: str) -> str:
    """
    Find and launch an application by name.
    Returns status string.
    """
    name = app_name.strip()
    path = find_app(name.lower())

    if path:
        try:
            if path.startswith("start "):
                # Windows URI or shell start command
                subprocess.Popen(path, shell=True)
            else:
                subprocess.Popen(path, shell=True)
            logger.info(f"[LAUNCH] {name} → {path}")
            return f"Opening {name}, Sir."
        except Exception as e:
            logger.error(f"[LAUNCH ERROR] {name}: {e}")
            # Try shell fallback
            try:
                subprocess.Popen(["start", path], shell=True)
                return f"Opening {name}."
            except Exception as e2:
                return f"Could not open {name}: {e2}"
    else:
        # Last resort: try running the name directly with shell
        try:
            subprocess.Popen(name, shell=True)
            return f"Attempting to open {name}."
        except Exception as e:
            return f"Application '{name}' not found. Please install it or provide the path."


# ─── XAMPP Service Control ────────────────────────────────────────────────────
def xampp_start_apache() -> str:
    """Start XAMPP Apache server."""
    for bat in [r"C:\xampp\apache_start.bat", r"D:\xampp\apache_start.bat"]:
        if os.path.exists(bat):
            subprocess.Popen([bat], shell=True)
            time.sleep(1)
            return "Apache server starting, Sir."
    # Try net start
    try:
        result = subprocess.run(["net", "start", "Apache2.4"],
                               capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            return "Apache service started."
    except Exception:
        pass
    return launch("xampp")


def xampp_stop_apache() -> str:
    for bat in [r"C:\xampp\apache_stop.bat"]:
        if os.path.exists(bat):
            subprocess.Popen([bat], shell=True)
            return "Apache stopped."
    try:
        subprocess.run(["net", "stop", "Apache2.4"], timeout=10)
        return "Apache service stopped."
    except Exception:
        return "Could not stop Apache. Use XAMPP control panel."


def xampp_start_mysql() -> str:
    for bat in [r"C:\xampp\mysql_start.bat"]:
        if os.path.exists(bat):
            subprocess.Popen([bat], shell=True)
            return "MySQL starting."
    try:
        subprocess.run(["net", "start", "MySQL"], timeout=10)
        return "MySQL started."
    except Exception:
        return launch("xampp")


# ─── System Actions ───────────────────────────────────────────────────────────
def volume_set(direction: str, amount: int = 5) -> str:
    """Control system volume using pyautogui."""
    try:
        import pyautogui as pg
        key = 'volumeup' if direction == 'up' else 'volumedown'
        for _ in range(amount):
            pg.press(key)
        return f"Volume {'increased' if direction == 'up' else 'decreased'}, Sir."
    except Exception as e:
        return f"Volume control error: {e}"


def lock_screen() -> str:
    subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"])
    return "Screen locked."


def take_screenshot(filename: str = None) -> str:
    try:
        import pyautogui as pg
        if not filename:
            filename = os.path.join(os.path.expanduser("~"), "Desktop",
                                    f"jarvis_{int(time.time())}.png")
        img = pg.screenshot()
        img.save(filename)
        return f"Screenshot saved to Desktop."
    except Exception as e:
        return f"Screenshot failed: {e}"


def get_installed_apps() -> list:
    """List installed app names from Registry."""
    apps = []
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                             r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall")
        i = 0
        while True:
            try:
                subkey = winreg.EnumKey(key, i)
                skey = winreg.OpenKey(key, subkey)
                try:
                    name, _ = winreg.QueryValueEx(skey, "DisplayName")
                    apps.append(name)
                except Exception:
                    pass
                i += 1
            except OSError:
                break
    except Exception:
        pass
    return apps
