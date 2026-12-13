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
import shutil
import subprocess
import logging
import time
import winreg
import difflib
from pathlib import Path
from typing import Optional, Tuple

logger = logging.getLogger("JARVIS.AppControl")

_USER_HOME = str(Path.home())
_LOCAL_APP = os.environ.get("LOCALAPPDATA", os.path.join(_USER_HOME, "AppData", "Local"))
_ROAMING_APP = os.environ.get("APPDATA", os.path.join(_USER_HOME, "AppData", "Roaming"))
_PROG_FILES = os.environ.get("PROGRAMFILES", r"C:\Program Files")
_PROG_FILES_X86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")

# ─── Canonical App Registry with Typo/Alias Variants ────────────────────────
APP_REGISTRY = {
    "chrome": [
        "chrome", "google chrome", "chrome browser", "google chrome browser",
        "chrom", "crome", "chorem", "gchrome", "googlechrome"
    ],
    "brave": [
        "brave", "brave browser"
    ],
    "edge": [
        "edge", "microsoft edge", "ms edge", "msedge"
    ],
    "firefox": [
        "firefox", "mozilla firefox", "fire fox"
    ],
    "notepad": [
        "notepad", "note pad", "text editor"
    ],
    "calculator": [
        "calculator", "calc"
    ],
    "vscode": [
        "vscode", "vs code", "visual studio code", "code"
    ],
    "file explorer": [
        "file explorer", "explorer", "files", "my computer", "this pc", "file manager"
    ],
    "spotify": [
        "spotify"
    ],
    "task manager": [
        "task manager", "taskmanager", "taskmgr"
    ],
    "terminal": [
        "terminal", "windows terminal", "cmd", "command prompt", "powershell"
    ],
    "paint": [
        "paint", "mspaint"
    ],
    "word": [
        "word", "microsoft word", "winword"
    ],
    "excel": [
        "excel", "microsoft excel"
    ],
    "powerpoint": [
        "powerpoint", "power point", "ppt"
    ],
    "xampp": [
        "xampp", "xampp control"
    ],
    "discord": [
        "discord"
    ],
    "telegram": [
        "telegram"
    ],
    "zoom": [
        "zoom"
    ],
    "whatsapp": [
        "whatsapp", "whats app"
    ],
}


def resolve_app_name(raw_name: str, cutoff: float = 0.6) -> Optional[str]:
    """
    Normalize and fuzzy-match app names against APP_REGISTRY.
    Returns canonical app name if matched with confidence >= cutoff, else None.
    """
    if not raw_name:
        return None
    cleaned = raw_name.lower().strip()
    for prefix in ("the ", "app ", "browser ", "application "):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix):].strip()
    for suffix in (" app", " browser", " application"):
        if cleaned.endswith(suffix):
            cleaned = cleaned[:-len(suffix)].strip()

    # 1. Direct canonical match
    if cleaned in APP_REGISTRY:
        return cleaned

    # 2. Direct alias match
    for canonical, aliases in APP_REGISTRY.items():
        if cleaned in aliases:
            return canonical

    # 3. Fuzzy match across all candidates
    candidates_map = {}
    for canonical, aliases in APP_REGISTRY.items():
        candidates_map[canonical] = canonical
        for a in aliases:
            candidates_map[a] = canonical

    matches = difflib.get_close_matches(cleaned, candidates_map.keys(), n=1, cutoff=cutoff)
    if matches:
        return candidates_map[matches[0]]

    return None

# ─── Hardcoded known paths (checked first for speed) ─────────────────────────
_KNOWN = {
    # Browsers
    "chrome": [
        os.path.join(_PROG_FILES, r"Google\Chrome\Application\chrome.exe"),
        os.path.join(_PROG_FILES_X86, r"Google\Chrome\Application\chrome.exe"),
        os.path.join(_LOCAL_APP, r"Google\Chrome\Application\chrome.exe"),
    ],
    "google chrome": ["chrome"],   # alias
    "edge": [
        os.path.join(_PROG_FILES_X86, r"Microsoft\Edge\Application\msedge.exe"),
        os.path.join(_PROG_FILES, r"Microsoft\Edge\Application\msedge.exe"),
    ],
    "microsoft edge": ["edge"],
    "firefox": [
        os.path.join(_PROG_FILES, r"Mozilla Firefox\firefox.exe"),
        os.path.join(_PROG_FILES_X86, r"Mozilla Firefox\firefox.exe"),
    ],
    "brave": [
        os.path.join(_PROG_FILES, r"BraveSoftware\Brave-Browser\Application\brave.exe"),
        os.path.join(_LOCAL_APP, r"BraveSoftware\Brave-Browser\Application\brave.exe"),
    ],

    # Development
    "vscode": [
        os.path.join(_LOCAL_APP, r"Programs\Microsoft VS Code\Code.exe"),
        os.path.join(_PROG_FILES, r"Microsoft VS Code\Code.exe"),
    ],
    "vs code": ["vscode"],
    "visual studio code": ["vscode"],
    "pycharm": [
        os.path.join(_PROG_FILES, r"JetBrains\PyCharm Community Edition 2024.1\bin\pycharm64.exe"),
        os.path.join(_PROG_FILES, r"JetBrains\PyCharm Professional Edition 2024.1\bin\pycharm64.exe"),
    ],
    "intellij": [
        os.path.join(_PROG_FILES, r"JetBrains\IntelliJ IDEA 2024.1\bin\idea64.exe"),
    ],
    "android studio": [
        os.path.join(_PROG_FILES, r"Android\Android Studio\bin\studio64.exe"),
    ],
    "git bash": [
        os.path.join(_PROG_FILES, r"Git\git-bash.exe"),
    ],
    "postman": [
        os.path.join(_LOCAL_APP, r"Postman\Postman.exe"),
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
        os.path.join(_PROG_FILES, r"MySQL\MySQL Workbench 8.0\MySQLWorkbench.exe"),
    ],
    "dbeaver": [
        os.path.join(_PROG_FILES, r"DBeaver\dbeaver.exe"),
        os.path.join(_LOCAL_APP, r"DBeaver\dbeaver.exe"),
    ],

    # Office
    "word": [
        os.path.join(_PROG_FILES, r"Microsoft Office\root\Office16\WINWORD.EXE"),
        os.path.join(_PROG_FILES_X86, r"Microsoft Office\root\Office16\WINWORD.EXE"),
    ],
    "microsoft word": ["word"],
    "excel": [
        os.path.join(_PROG_FILES, r"Microsoft Office\root\Office16\EXCEL.EXE"),
        os.path.join(_PROG_FILES_X86, r"Microsoft Office\root\Office16\EXCEL.EXE"),
    ],
    "powerpoint": [
        os.path.join(_PROG_FILES, r"Microsoft Office\root\Office16\POWERPNT.EXE"),
    ],
    "outlook": [
        os.path.join(_PROG_FILES, r"Microsoft Office\root\Office16\OUTLOOK.EXE"),
    ],
    "teams": [
        os.path.join(_LOCAL_APP, r"Microsoft\Teams\Update.exe"),
        os.path.join(_PROG_FILES, r"Microsoft\Teams\current\Teams.exe"),
    ],

    # Media
    "spotify": [
        os.path.join(_ROAMING_APP, r"Spotify\Spotify.exe"),
        os.path.join(_LOCAL_APP, r"Microsoft\WindowsApps\Spotify.exe"),
    ],
    "vlc": [
        os.path.join(_PROG_FILES, r"VideoLAN\VLC\vlc.exe"),
        os.path.join(_PROG_FILES_X86, r"VideoLAN\VLC\vlc.exe"),
    ],
    "media player": [
        os.path.join(_PROG_FILES, r"Windows Media Player\wmplayer.exe"),
    ],

    # Communication
    "discord": [
        os.path.join(_ROAMING_APP, r"discord\Discord.exe"),
    ],
    "telegram": [
        os.path.join(_ROAMING_APP, r"Telegram Desktop\Telegram.exe"),
        os.path.join(_LOCAL_APP, r"Telegram Desktop\Telegram.exe"),
    ],
    "zoom": [
        os.path.join(_ROAMING_APP, r"Zoom\bin\Zoom.exe"),
    ],
    "whatsapp": [
        os.path.join(_LOCAL_APP, r"WhatsApp\WhatsApp.exe"),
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
        _PROG_FILES,
        _PROG_FILES_X86,
        os.path.join(_LOCAL_APP, "Programs"),
        _ROAMING_APP,
        _LOCAL_APP,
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


def find_chrome() -> Optional[str]:
    r"""
    Locate chrome.exe from:
    1. C:\Program Files\Google\Chrome\Application\chrome.exe
    2. C:\Program Files (x86)\Google\Chrome\Application\chrome.exe
    3. %LOCALAPPDATA%\Google\Chrome\Application\chrome.exe
    4. Registry: HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe
    """
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.join(_LOCAL_APP, r"Google\Chrome\Application\chrome.exe"),
        os.path.join(_PROG_FILES, r"Google\Chrome\Application\chrome.exe"),
        os.path.join(_PROG_FILES_X86, r"Google\Chrome\Application\chrome.exe"),
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            logger.info(f"[CHROME] Located at path: {c}")
            return c

    # Registry lookup: HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe
    reg_roots = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe"),
    ]
    for root, subkey in reg_roots:
        try:
            with winreg.OpenKey(root, subkey) as k:
                val, _ = winreg.QueryValueEx(k, "")
                if val and os.path.isfile(val):
                    logger.info(f"[CHROME] Located via registry: {val}")
                    return val
        except Exception:
            pass

    # PATH lookup fallback
    which = shutil.which("chrome") or shutil.which("chrome.exe")
    if which and os.path.isfile(which):
        logger.info(f"[CHROME] Located via PATH: {which}")
        return which

    return None


def verify_chrome_launch(timeout: float = 3.0) -> bool:
    """Verify with psutil that a chrome.exe process exists within timeout seconds."""
    import psutil
    end_time = time.time() + timeout
    while time.time() < end_time:
        for proc in psutil.process_iter(['name']):
            try:
                if proc.info['name'] and proc.info['name'].lower() == 'chrome.exe':
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        time.sleep(0.2)
    return False


def launch_chrome(url: Optional[str] = None) -> Tuple[bool, str]:
    """
    Launch Chrome for real using os.startfile or subprocess.Popen.
    Verify launch with psutil within 4 seconds.
    """
    chrome_path = find_chrome()
    if not chrome_path:
        logger.error("[CHROME] chrome.exe not found at the expected paths.")
        return False, "Chrome not found at the expected paths."

    target_url = url or "https://www.google.com"
    logger.info(f"[CHROME] Launching Chrome (url: {target_url}) via path: {chrome_path}")
    launched = False

    # Strategy 1: os.startfile if standalone
    if not url:
        try:
            os.startfile(chrome_path)
            launched = True
            logger.info("[CHROME] Launched via os.startfile")
        except Exception as se_err:
            logger.debug(f"[CHROME] os.startfile failed: {se_err}")

    # Strategy 2: subprocess.Popen
    if not launched:
        try:
            proc = subprocess.Popen([chrome_path, target_url])
            launched = True
            logger.info(f"[CHROME] Process spawned with PID: {proc.pid}")
        except Exception as e:
            logger.warning(f"[CHROME] Direct Popen failed: {e}. Trying fallback 'cmd /c start chrome'...")
            try:
                cmd = f'cmd /c start chrome "{target_url}"'
                subprocess.Popen(cmd, shell=True)
                launched = True
            except Exception as e2:
                logger.error(f"[CHROME] Fallback launch failed: {e2}")
                return False, f"Failed to launch Chrome: {e2}"

    if verify_chrome_launch(timeout=4.0):
        logger.info("[CHROME] Successfully verified chrome.exe running via psutil.")
        if url:
            return True, f"Opened {url} in Chrome, Sir."
        return True, "Opening Google Chrome, Sir."
    else:
        logger.error("[CHROME] Failed to verify chrome.exe running within 4 seconds.")
        return False, "Failed to launch Chrome: process did not start within 4 seconds."


def find_app(name: str) -> Optional[str]:
    """
    Find application executable by canonical or alias name.
    Returns executable path string or None if not found.
    """
    name_lower = name.lower().strip()
    canonical = resolve_app_name(name_lower) or name_lower

    if canonical == "chrome":
        chrome = find_chrome()
        if chrome:
            return chrome

    # 1. Check hardcoded known paths
    paths = _resolve_alias(canonical)
    for path in paths:
        if path.startswith("start "):
            return path
        if os.path.exists(path):
            return path
        if os.sep not in path and "/" not in path:
            return path

    # 2. Windows Registry
    reg = _find_in_registry(canonical)
    if reg:
        return reg

    # 3. Program Files scan
    scan = _find_in_programs(canonical)
    if scan:
        return scan

    # 4. System PATH
    path_found = _find_in_path(canonical)
    if path_found:
        return path_found

    return None


def launch(app_name: str) -> str:
    """
    Find and launch an application by name with fuzzy-matching.
    Returns honest status string.
    """
    name = app_name.strip()
    canonical = resolve_app_name(name, cutoff=0.6)

    if not canonical:
        logger.warning(f"[LAUNCH] App name not recognized with >= 0.6 confidence: '{name}'")
        return f"Which app did you mean, Sir? I didn't recognize '{name}'."

    logger.info(f"[LAUNCH] Resolved '{name}' -> '{canonical}'")

    if canonical == "chrome":
        ok, msg = launch_chrome()
        return msg

    path = find_app(canonical)

    if path:
        try:
            if path.startswith("start "):
                subprocess.Popen(path, shell=True)
            elif os.path.isfile(path):
                subprocess.Popen([path])
            else:
                subprocess.Popen(f'"{path}"', shell=True)
            logger.info(f"[LAUNCH] {canonical} → {path}")
            return f"Opening {canonical}, Sir."
        except Exception as e:
            logger.error(f"[LAUNCH ERROR] {canonical}: {e}")
            return f"Failed to open {canonical}: {e}"
    else:
        return f"Application '{canonical}' not found on this system."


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
