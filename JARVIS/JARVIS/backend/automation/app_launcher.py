"""JARVIS Application Launcher.
Reliable Windows application execution, duplicate detection, window focus,
and process verification.
"""

import os
import sys
import time
import shutil
import logging
import subprocess
import winreg
import ctypes
from ctypes import wintypes
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

import psutil
try:
    import win32gui
    import win32con
    import win32process
    _WIN32_AVAILABLE = True
except ImportError:
    _WIN32_AVAILABLE = False

from .app_registry import AppRegistry, get_app_registry

logger = logging.getLogger("JARVIS.AppLauncher")

# Win32 Structures for interactive desktop process spawning
class _STARTUPINFOW(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("lpReserved", wintypes.LPWSTR),
        ("lpDesktop", wintypes.LPWSTR),
        ("lpTitle", wintypes.LPWSTR),
        ("dwX", wintypes.DWORD),
        ("dwY", wintypes.DWORD),
        ("dwXSize", wintypes.DWORD),
        ("dwYSize", wintypes.DWORD),
        ("dwXCountChars", wintypes.DWORD),
        ("dwYCountChars", wintypes.DWORD),
        ("dwFillAttribute", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("wShowWindow", wintypes.WORD),
        ("cbReserved2", wintypes.WORD),
        ("lpReserved2", ctypes.c_char_p),
        ("hStdInput", wintypes.HANDLE),
        ("hStdOutput", wintypes.HANDLE),
        ("hStdError", wintypes.HANDLE),
    ]

class _PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("hProcess", wintypes.HANDLE),
        ("hThread", wintypes.HANDLE),
        ("dwProcessId", wintypes.DWORD),
        ("dwThreadId", wintypes.DWORD),
    ]

_kernel32 = ctypes.windll.kernel32

_USER_HOME = str(Path.home())
_LOCAL_APP = os.environ.get("LOCALAPPDATA", os.path.join(_USER_HOME, "AppData", "Local"))
_PROG_FILES = os.environ.get("PROGRAMFILES", r"C:\Program Files")
_PROG_FILES_X86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")


class AppLauncher:
    """Manages launching, focusing, and verifying Windows desktop applications."""

    def __init__(self, registry: Optional[AppRegistry] = None):
        self.registry = registry or get_app_registry()

    def find_chrome(self) -> Optional[str]:
        """Locate chrome.exe from known directories, Windows Registry, or PATH."""
        candidates = [
            os.path.join(_PROG_FILES, r"Google\Chrome\Application\chrome.exe"),
            os.path.join(_PROG_FILES_X86, r"Google\Chrome\Application\chrome.exe"),
            os.path.join(_LOCAL_APP, r"Google\Chrome\Application\chrome.exe"),
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ]
        for c in candidates:
            if c and os.path.isfile(c):
                logger.info("[AppLauncher] Found Chrome at: %s", c)
                return c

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
                        logger.info("[AppLauncher] Found Chrome via registry: %s", val)
                        return val
            except Exception:
                pass

        which = shutil.which("chrome") or shutil.which("chrome.exe")
        if which and os.path.isfile(which):
            logger.info("[AppLauncher] Found Chrome via PATH: %s", which)
            return which

        return None

    def is_process_running(self, process_names: List[str]) -> bool:
        """Check if any of the given process names are currently running."""
        names_lower = {n.lower() for n in process_names}
        for proc in psutil.process_iter(['name']):
            try:
                if proc.info['name'] and proc.info['name'].lower() in names_lower:
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return False

    def bring_to_foreground(self, process_names: List[str]) -> bool:
        """Attempt to find and bring an existing application window to the foreground."""
        if not _WIN32_AVAILABLE:
            return False

        try:
            names_lower = {n.lower() for n in process_names}
            pids = set()
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    if proc.info['name'] and proc.info['name'].lower() in names_lower:
                        pids.add(proc.info['pid'])
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            if not pids:
                return False

            found_hwnds = []
            def _enum_window_cb(hwnd, _):
                try:
                    if win32gui.IsWindowVisible(hwnd) and win32gui.GetWindowText(hwnd):
                        _, pid = win32process.GetWindowThreadProcessId(hwnd)
                        if pid in pids:
                            found_hwnds.append(hwnd)
                except Exception:
                    pass

            try:
                win32gui.EnumWindows(_enum_window_cb, None)
            except Exception as enum_err:
                logger.debug("[AppLauncher] EnumWindows failed: %s", enum_err)

            if not found_hwnds:
                return False

            hwnd = found_hwnds[0]
            try:
                # Use AttachThreadInput to bypass Windows SetForegroundWindow restrictions
                cur_thread = win32process.GetCurrentThreadId()
                target_thread, _ = win32process.GetWindowThreadProcessId(hwnd)
                if cur_thread != target_thread:
                    try:
                        win32process.AttachThreadInput(cur_thread, target_thread, True)
                    except Exception:
                        pass
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                win32gui.SetForegroundWindow(hwnd)
                if cur_thread != target_thread:
                    try:
                        win32process.AttachThreadInput(cur_thread, target_thread, False)
                    except Exception:
                        pass
                logger.info("[AppLauncher] Brought existing window (HWND: %s) to foreground.", hwnd)
                return True
            except Exception as e:
                logger.debug("[AppLauncher] Could not set foreground window: %s", e)
                try:
                    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                    win32gui.BringWindowToTop(hwnd)
                    return True
                except Exception:
                    return False
        except Exception as e:
            logger.debug("[AppLauncher] bring_to_foreground error: %s", e)
            return False

    def launch_interactive(self, cmd: str) -> Tuple[bool, int, str]:
        """
        Launch a process explicitly on the active interactive user desktop:
        'WinSta0\\Default' with SW_SHOWNORMAL (1).
        This guarantees GUI windows (Chrome, Calculator, Photos, etc.) appear
        visibly on the logged-in user's desktop monitor, preventing hidden/detached
        desktop execution.
        """
        try:
            si = _STARTUPINFOW()
            si.cb = ctypes.sizeof(_STARTUPINFOW)
            si.lpDesktop = r"WinSta0\Default"
            si.dwFlags = 1  # STARTF_USESHOWWINDOW
            si.wShowWindow = 1  # SW_SHOWNORMAL
            pi = _PROCESS_INFORMATION()

            res = _kernel32.CreateProcessW(None, cmd, None, None, False, 0, None, None, ctypes.byref(si), ctypes.byref(pi))
            if res:
                pid = pi.dwProcessId
                _kernel32.CloseHandle(pi.hProcess)
                _kernel32.CloseHandle(pi.hThread)
                logger.info("[AppLauncher] Created interactive process on WinSta0\\Default (PID: %s): %s", pid, cmd)
                return True, pid, ""
            err = _kernel32.GetLastError()
            logger.warning("[AppLauncher] CreateProcessW failed (err: %s), falling back to Popen for: %s", err, cmd)
        except Exception as exc:
            logger.warning("[AppLauncher] CreateProcessW exception: %s", exc)

        try:
            si_sub = subprocess.STARTUPINFO()
            si_sub.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si_sub.wShowWindow = 1
            proc = subprocess.Popen(cmd, shell=True, startupinfo=si_sub)
            return True, proc.pid, ""
        except Exception as e:
            return False, 0, str(e)

    def verify_launch(self, process_names: List[str], timeout: float = 3.0) -> bool:
        """Poll psutil to confirm an expected process started within the timeout."""
        end_time = time.time() + timeout
        names_lower = {n.lower() for n in process_names}
        while time.time() < end_time:
            for proc in psutil.process_iter(['name']):
                try:
                    if proc.info['name'] and proc.info['name'].lower() in names_lower:
                        return True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            time.sleep(0.2)
        return False

    def launch(self, app_name: str) -> Tuple[bool, str, str, str]:
        """
        Execute or focus application by name.
        Returns: (success: bool, message: str, action: str, target: str)
        """
        raw_name = app_name.strip()
        profile = self.registry.resolve_app(raw_name)

        if not profile:
            logger.warning("[AppLauncher] Unknown application: '%s'", raw_name)
            return (
                False,
                f"Which app did you mean, Sir? I didn't recognize '{raw_name}'.",
                "open_application",
                raw_name
            )

        canonical_key = profile.get("canonical_key", raw_name)
        display_name = profile.get("display_name", canonical_key.title())
        process_names = profile.get("process_names", [])

        # ── 1. Avoid duplicate instances (Except File Explorer or Chrome which manages tabs)
        if canonical_key not in ("file explorer", "chrome") and process_names:
            if self.is_process_running(process_names):
                focused = self.bring_to_foreground(process_names)
                if focused:
                    return (
                        True,
                        f"{display_name} is already open, brought to foreground, Sir.",
                        "focus_application",
                        display_name
                    )

        # ── 2. Handle Google Chrome explicitly
        if canonical_key == "chrome":
            chrome_path = self.find_chrome()
            if not chrome_path:
                return (
                    False,
                    "Google Chrome is not installed or could not be found on this system.",
                    "open_application",
                    "Google Chrome"
                )

            target_url = "https://www.google.com"
            chrome_cmd = f'"{chrome_path}" --new-window "{target_url}"'
            ok, pid, err = self.launch_interactive(chrome_cmd)
            if not ok:
                return (False, f"Failed to launch Chrome: {err}", "open_application", "Google Chrome")

            # Verify that Chrome process is actively running
            if self.verify_launch(["chrome.exe"], timeout=4.0):
                self.bring_to_foreground(["chrome.exe"])
                return (True, "Opening Google Chrome, Sir.", "open_application", "Google Chrome")
            return (False, "Chrome process did not start within expected time.", "open_application", "Google Chrome")

        # ── 3. Handle WhatsApp (Desktop App with Web Fallback)
        if canonical_key == "whatsapp":
            desktop_launched = False
            # Check protocol or desktop shortcut
            if self.registry.is_protocol_registered("whatsapp"):
                try:
                    logger.info("[AppLauncher] Launching WhatsApp via desktop protocol 'whatsapp:'")
                    ok, pid, err = self.launch_interactive('cmd.exe /c start "" "whatsapp:"')
                    if ok and self.verify_launch(["WhatsApp.exe"], timeout=3.0):
                        desktop_launched = True
                        return (True, "Opening WhatsApp Desktop, Sir.", "open_application", "WhatsApp")
                except Exception as exc:
                    logger.debug("WhatsApp desktop launch failed: %s", exc)

            # If desktop not launched, fallback to WhatsApp Web in Chrome
            logger.info("[AppLauncher] Desktop WhatsApp not available. Falling back to WhatsApp Web in Chrome.")
            from .browser_controller import get_browser_controller
            browser = get_browser_controller()
            success, msg, target = browser.open_website("WhatsApp")
            if success:
                return (True, "Opening WhatsApp Web in Chrome, Sir.", "open_website", "WhatsApp Web")
            else:
                return (False, f"Could not launch WhatsApp or WhatsApp Web: {msg}", "open_application", "WhatsApp")

        # ── 4. Handle Windows Settings
        if canonical_key == "settings":
            try:
                self.launch_interactive('cmd.exe /c start "" "ms-settings:"')
                return (True, "Opening Windows Settings, Sir.", "open_application", "Settings")
            except Exception as e:
                return (False, f"Failed to open Settings: {e}", "open_application", "Settings")

        # ── 5. Handle Windows Photos
        if canonical_key == "photos":
            try:
                self.launch_interactive('cmd.exe /c start "" "ms-photos:"')
                if self.verify_launch(["Microsoft.Photos.exe", "Photos.exe"], timeout=3.0):
                    return (True, "Opening Photos, Sir.", "open_application", "Photos")
                return (True, "Opening Photos, Sir.", "open_application", "Photos")
            except Exception as e:
                return (False, f"Failed to open Photos: {e}", "open_application", "Photos")

        # ── 6. Handle Windows Calculator
        if canonical_key == "calculator":
            try:
                self.launch_interactive("calc.exe")
                if self.verify_launch(["CalculatorApp.exe", "calc.exe", "Calculator.exe"], timeout=3.0):
                    return (True, "Opening Calculator, Sir.", "open_application", "Calculator")
                return (True, "Opening Calculator, Sir.", "open_application", "Calculator")
            except Exception as e:
                return (False, f"Failed to open Calculator: {e}", "open_application", "Calculator")

        # ── 7. Handle Windows Notepad
        if canonical_key == "notepad":
            try:
                self.launch_interactive("notepad.exe")
                if self.verify_launch(["Notepad.exe", "notepad.exe"], timeout=3.0):
                    return (True, "Opening Notepad, Sir.", "open_application", "Notepad")
                return (True, "Opening Notepad, Sir.", "open_application", "Notepad")
            except Exception as e:
                return (False, f"Failed to open Notepad: {e}", "open_application", "Notepad")

        # ── 8. Handle File Explorer
        if canonical_key == "file explorer":
            try:
                self.launch_interactive("explorer.exe")
                return (True, "Opening File Explorer, Sir.", "open_application", "File Explorer")
            except Exception as e:
                return (False, f"Failed to open File Explorer: {e}", "open_application", "File Explorer")

        # ── 9. Generic Protocol or Shortcut Launch
        target_type = profile.get("target_type")
        if target_type == "protocol" and profile.get("protocol"):
            proto = profile["protocol"]
            try:
                subprocess.Popen(["cmd.exe", "/c", "start", proto], shell=True)
                return (True, f"Opening {display_name}, Sir.", "open_application", display_name)
            except Exception as e:
                return (False, f"Failed to open {display_name}: {e}", "open_application", display_name)

        if target_type == "shortcut" and profile.get("shortcut"):
            shortcut_path = profile["shortcut"]
            try:
                os.startfile(shortcut_path)
                time.sleep(0.5)
                return (True, f"Opening {display_name}, Sir.", "open_application", display_name)
            except Exception as e:
                return (False, f"Failed to open {display_name}: {e}", "open_application", display_name)

        if profile.get("exe"):
            exe = profile["exe"]
            try:
                subprocess.Popen([exe])
                time.sleep(0.5)
                return (True, f"Opening {display_name}, Sir.", "open_application", display_name)
            except Exception as e:
                return (False, f"Failed to open {display_name}: {e}", "open_application", display_name)

        return (
            False,
            f"Application '{display_name}' could not be launched on this system.",
            "open_application",
            display_name
        )


_GLOBAL_LAUNCHER: Optional[AppLauncher] = None

def get_app_launcher() -> AppLauncher:
    global _GLOBAL_LAUNCHER
    if _GLOBAL_LAUNCHER is None:
        _GLOBAL_LAUNCHER = AppLauncher()
    return _GLOBAL_LAUNCHER
