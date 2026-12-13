"""JARVIS Application Registry.
Dynamic discovery, normalization, and fuzzy matching for Windows applications.
"""

import os
import sys
import winreg
import difflib
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

logger = logging.getLogger("JARVIS.AppRegistry")

_USER_HOME = str(Path.home())
_LOCAL_APP = os.environ.get("LOCALAPPDATA", os.path.join(_USER_HOME, "AppData", "Local"))
_ROAMING_APP = os.environ.get("APPDATA", os.path.join(_USER_HOME, "AppData", "Roaming"))
_PROG_FILES = os.environ.get("PROGRAMFILES", r"C:\Program Files")
_PROG_FILES_X86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")

START_MENU_DIRS = [
    r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs",
    os.path.join(_ROAMING_APP, r"Microsoft\Windows\Start Menu\Programs"),
]

# Canonical application profiles with process names and execution targets
CANONICAL_APPS: Dict[str, Dict[str, Any]] = {
    "chrome": {
        "aliases": [
            "chrome", "google chrome", "chrome browser", "google chrome browser",
            "chrom", "crome", "chorem", "gchrome", "googlechrome"
        ],
        "target_type": "exe",
        "process_names": ["chrome.exe"],
        "display_name": "Google Chrome",
    },
    "calculator": {
        "aliases": ["calculator", "calc", "windows calculator"],
        "target_type": "protocol_or_exe",
        "protocol": "ms-calculator:",
        "exe": "calc.exe",
        "process_names": ["CalculatorApp.exe", "calc.exe", "Calculator.exe"],
        "display_name": "Calculator",
    },
    "photos": {
        "aliases": [
            "photos", "photo viewer", "windows photos", "image viewer",
            "microsoft photos", "ms photos"
        ],
        "target_type": "protocol",
        "protocol": "ms-photos:",
        "process_names": ["Microsoft.Photos.exe", "Photos.exe"],
        "display_name": "Photos",
    },
    "notepad": {
        "aliases": ["notepad", "text editor", "note pad"],
        "target_type": "exe",
        "exe": "notepad.exe",
        "process_names": ["Notepad.exe", "notepad.exe"],
        "display_name": "Notepad",
    },
    "file explorer": {
        "aliases": [
            "file explorer", "explorer", "files", "my computer",
            "this pc", "file manager", "windows explorer"
        ],
        "target_type": "exe",
        "exe": "explorer.exe",
        "process_names": ["explorer.exe"],
        "display_name": "File Explorer",
    },
    "whatsapp": {
        "aliases": ["whatsapp", "whats app", "whatsapp desktop"],
        "target_type": "hybrid_app_or_web",
        "protocol": "whatsapp:",
        "process_names": ["WhatsApp.exe"],
        "web_fallback": "https://web.whatsapp.com",
        "display_name": "WhatsApp",
    },
    "settings": {
        "aliases": [
            "settings", "windows settings", "pc settings",
            "system settings", "ms settings", "control panel settings"
        ],
        "target_type": "protocol",
        "protocol": "ms-settings:",
        "process_names": ["SystemSettings.exe"],
        "display_name": "Settings",
    },
    "terminal": {
        "aliases": ["terminal", "windows terminal", "cmd", "command prompt", "powershell"],
        "target_type": "exe",
        "exe": "wt.exe",
        "fallback_exe": "cmd.exe",
        "process_names": ["WindowsTerminal.exe", "wt.exe", "cmd.exe", "powershell.exe"],
        "display_name": "Terminal",
    },
    "vscode": {
        "aliases": ["vscode", "vs code", "visual studio code", "code"],
        "target_type": "exe",
        "process_names": ["Code.exe"],
        "display_name": "Visual Studio Code",
    },
    "spotify": {
        "aliases": ["spotify", "spotify music"],
        "target_type": "protocol_or_exe",
        "protocol": "spotify:",
        "process_names": ["Spotify.exe"],
        "display_name": "Spotify",
    },
    "task manager": {
        "aliases": ["task manager", "taskmanager", "taskmgr"],
        "target_type": "exe",
        "exe": "taskmgr.exe",
        "process_names": ["Taskmgr.exe", "taskmgr.exe"],
        "display_name": "Task Manager",
    },
    "paint": {
        "aliases": ["paint", "mspaint"],
        "target_type": "protocol_or_exe",
        "protocol": "ms-paint:",
        "exe": "mspaint.exe",
        "process_names": ["mspaint.exe", "PaintApp.exe"],
        "display_name": "Paint",
    },
    "word": {
        "aliases": ["word", "microsoft word", "winword"],
        "target_type": "exe",
        "process_names": ["WINWORD.EXE"],
        "display_name": "Microsoft Word",
    },
    "excel": {
        "aliases": ["excel", "microsoft excel"],
        "target_type": "exe",
        "process_names": ["EXCEL.EXE"],
        "display_name": "Microsoft Excel",
    },
    "powerpoint": {
        "aliases": ["powerpoint", "power point", "ppt", "microsoft powerpoint"],
        "target_type": "exe",
        "process_names": ["POWERPNT.EXE"],
        "display_name": "Microsoft PowerPoint",
    },
}


class AppRegistry:
    """Manages application detection and lookup across registry, Start Menu, and known paths."""

    def __init__(self):
        self._shortcuts_cache: Dict[str, str] = {}
        self._cache_timestamp = 0
        self.refresh_shortcuts()

    def refresh_shortcuts(self) -> None:
        """Scan Start Menu directories recursively for .lnk shortcuts."""
        shortcuts = {}
        for directory in START_MENU_DIRS:
            if not os.path.exists(directory):
                continue
            try:
                for root, _, files in os.walk(directory):
                    for file in files:
                        if file.lower().endswith(".lnk"):
                            name = file[:-4].strip().lower()
                            shortcuts[name] = os.path.join(root, file)
            except Exception as e:
                logger.debug("Error scanning start menu in %s: %e", directory, e)
        self._shortcuts_cache = shortcuts
        logger.info("[AppRegistry] Indexed %d Start Menu shortcuts.", len(shortcuts))

    def clean_name(self, name: str) -> str:
        """Normalize app name by stripping common command verbs and articles."""
        if not name:
            return ""
        s = name.lower().strip()
        for prefix in ("open ", "launch ", "start ", "run ", "the ", "app ", "browser ", "application "):
            if s.startswith(prefix):
                s = s[len(prefix):].strip()
        for suffix in (" app", " browser", " application"):
            if s.endswith(suffix):
                s = s[:-len(suffix)].strip()
        return s.strip()

    def resolve_app(self, raw_name: str, cutoff: float = 0.6) -> Optional[Dict[str, Any]]:
        """
        Fuzzy-match requested app name to canonical app or dynamic shortcut.
        Returns app profile dictionary or None if unrecognised.
        """
        cleaned = self.clean_name(raw_name)
        if not cleaned:
            return None

        # 1. Exact match against canonical app key
        if cleaned in CANONICAL_APPS:
            profile = dict(CANONICAL_APPS[cleaned])
            profile["canonical_key"] = cleaned
            return profile

        # 2. Match against canonical aliases
        for key, info in CANONICAL_APPS.items():
            if cleaned in info.get("aliases", []):
                profile = dict(info)
                profile["canonical_key"] = key
                return profile

        # 3. Fuzzy match against canonical aliases
        alias_to_key = {}
        for key, info in CANONICAL_APPS.items():
            alias_to_key[key] = key
            for a in info.get("aliases", []):
                alias_to_key[a] = key

        matches = difflib.get_close_matches(cleaned, alias_to_key.keys(), n=1, cutoff=cutoff)
        if matches:
            matched_key = alias_to_key[matches[0]]
            profile = dict(CANONICAL_APPS[matched_key])
            profile["canonical_key"] = matched_key
            logger.info("[AppRegistry] Fuzzy matched '%s' -> canonical '%s' (via '%s')",
                        raw_name, matched_key, matches[0])
            return profile

        # 4. Match against dynamic Start Menu shortcuts
        if cleaned in self._shortcuts_cache:
            shortcut_path = self._shortcuts_cache[cleaned]
            return {
                "canonical_key": cleaned,
                "display_name": cleaned.title(),
                "target_type": "shortcut",
                "shortcut": shortcut_path,
                "process_names": [f"{cleaned}.exe"],
            }

        shortcut_matches = difflib.get_close_matches(cleaned, self._shortcuts_cache.keys(), n=1, cutoff=cutoff)
        if shortcut_matches:
            match_name = shortcut_matches[0]
            shortcut_path = self._shortcuts_cache[match_name]
            logger.info("[AppRegistry] Fuzzy matched '%s' -> shortcut '%s'", raw_name, match_name)
            return {
                "canonical_key": match_name,
                "display_name": match_name.title(),
                "target_type": "shortcut",
                "shortcut": shortcut_path,
                "process_names": [f"{match_name}.exe"],
            }

        # 5. Registry App Paths lookup
        reg_path = self._find_in_registry(cleaned)
        if reg_path:
            return {
                "canonical_key": cleaned,
                "display_name": cleaned.title(),
                "target_type": "exe",
                "exe": reg_path,
                "process_names": [os.path.basename(reg_path)],
            }

        return None

    def _find_in_registry(self, name: str) -> Optional[str]:
        """Look up executable path in Windows Registry App Paths."""
        reg_roots = [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths"),
        ]
        target_exe = name if name.endswith(".exe") else f"{name}.exe"
        for root_key, subkey in reg_roots:
            try:
                with winreg.OpenKey(root_key, f"{subkey}\\{target_exe}") as k:
                    val, _ = winreg.QueryValueEx(k, "")
                    if val and os.path.exists(val):
                        return val
            except Exception:
                continue
        return None

    def is_protocol_registered(self, protocol_name: str) -> bool:
        """Check if a URI scheme protocol (e.g. 'whatsapp:', 'ms-photos:') is registered."""
        proto = protocol_name.rstrip(":")
        for root in (winreg.HKEY_CLASSES_ROOT, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(root, proto):
                    return True
            except Exception:
                pass
        return False


_GLOBAL_REGISTRY: Optional[AppRegistry] = None

def get_app_registry() -> AppRegistry:
    global _GLOBAL_REGISTRY
    if _GLOBAL_REGISTRY is None:
        _GLOBAL_REGISTRY = AppRegistry()
    return _GLOBAL_REGISTRY
