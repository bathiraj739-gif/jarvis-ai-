"""
JARVIS Device Manager — Unified Cross-Device Control
=====================================================
Controls:
  - Windows PC     (subprocess, pyautogui, winreg)
  - Android phone  (ADB — Android Debug Bridge)
  - Browser        (Playwright via automation/browser_control.py)
  - File System    (read / write / search)

Each device is a separate class with a standard interface:
    connect() -> bool
    status()  -> str
    execute(command: str, **kwargs) -> str

Usage:
    dm = DeviceManager()
    dm.phone.send_whatsapp("Arun", "I'll call later")
    dm.laptop.volume_up()
    dm.browser.open("https://chatgpt.com")

ADB setup (Android):
  1. Enable Developer Options on phone
  2. Enable USB Debugging
  3. Connect USB cable OR enable ADB over Wi-Fi:
       adb tcpip 5555
       adb connect <phone_ip>:5555

Author: JARVIS Core
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import List, Optional, Tuple

logger = logging.getLogger("JARVIS.DeviceManager")


import ctypes
from ctypes import POINTER, c_float
try:
    from comtypes import COMMETHOD, GUID, IUnknown, CLSCTX_ALL, CoInitialize, CoUninitialize
    from comtypes.client import CreateObject

    CLSID_MMDeviceEnumerator = GUID('{BCDE0395-E52F-467C-8E3D-C4579291692E}')
    IID_IMMDeviceEnumerator = GUID('{A95664D2-9614-4F35-A746-DE8DB63617E6}')
    IID_IAudioEndpointVolume = GUID('{5CDF2C82-841E-4546-9722-0CF74078229A}')

    class IAudioEndpointVolume(IUnknown):
        _iid_ = IID_IAudioEndpointVolume
        _methods_ = [
            COMMETHOD([], ctypes.HRESULT, 'RegisterControlChangeNotify'),
            COMMETHOD([], ctypes.HRESULT, 'UnregisterControlChangeNotify'),
            COMMETHOD([], ctypes.HRESULT, 'GetChannelCount',
                      (['out'], POINTER(ctypes.c_uint), 'pnChannelCount')),
            COMMETHOD([], ctypes.HRESULT, 'SetMasterVolumeLevel',
                      (['in'], c_float, 'fLevelDB'),
                      (['in'], POINTER(GUID), 'pguidEventContext')),
            COMMETHOD([], ctypes.HRESULT, 'SetMasterVolumeLevelScalar',
                      (['in'], c_float, 'fLevel'),
                      (['in'], POINTER(GUID), 'pguidEventContext')),
            COMMETHOD([], ctypes.HRESULT, 'GetMasterVolumeLevel',
                      (['out'], POINTER(c_float), 'pfLevelDB')),
            COMMETHOD([], ctypes.HRESULT, 'GetMasterVolumeLevelScalar',
                      (['out'], POINTER(c_float), 'pfLevel')),
            COMMETHOD([], ctypes.HRESULT, 'SetChannelVolumeLevel'),
            COMMETHOD([], ctypes.HRESULT, 'SetChannelVolumeLevelScalar'),
            COMMETHOD([], ctypes.HRESULT, 'GetChannelVolumeLevel'),
            COMMETHOD([], ctypes.HRESULT, 'GetChannelVolumeLevelScalar'),
            COMMETHOD([], ctypes.HRESULT, 'SetMute',
                      (['in'], ctypes.wintypes.BOOL, 'bMute'),
                      (['in'], POINTER(GUID), 'pguidEventContext')),
            COMMETHOD([], ctypes.HRESULT, 'GetMute',
                      (['out'], POINTER(ctypes.wintypes.BOOL), 'pbMute')),
            COMMETHOD([], ctypes.HRESULT, 'GetVolumeStepInfo'),
            COMMETHOD([], ctypes.HRESULT, 'VolumeStepUp'),
            COMMETHOD([], ctypes.HRESULT, 'VolumeStepDown'),
            COMMETHOD([], ctypes.HRESULT, 'QueryHardwareSupport'),
            COMMETHOD([], ctypes.HRESULT, 'GetVolumeRange'),
        ]

    class IMMDevice(IUnknown):
        _iid_ = GUID('{D666063F-1587-4E43-81F1-B948E807363F}')
        _methods_ = [
            COMMETHOD([], ctypes.HRESULT, 'Activate',
                      (['in'], POINTER(GUID), 'iid'),
                      (['in'], ctypes.c_ulong, 'dwClsCtx'),
                      (['in'], POINTER(ctypes.c_int), 'pActivationParams'),
                      (['out'], POINTER(POINTER(IUnknown)), 'ppInterface')),
            COMMETHOD([], ctypes.HRESULT, 'OpenPropertyStore'),
            COMMETHOD([], ctypes.HRESULT, 'GetId'),
            COMMETHOD([], ctypes.HRESULT, 'GetState'),
        ]

    class IMMDeviceEnumerator(IUnknown):
        _iid_ = IID_IMMDeviceEnumerator
        _methods_ = [
            COMMETHOD([], ctypes.HRESULT, 'EnumAudioEndpoints'),
            COMMETHOD([], ctypes.HRESULT, 'GetDefaultAudioEndpoint',
                      (['in'], ctypes.c_int, 'dataFlow'),
                      (['in'], ctypes.c_int, 'role'),
                      (['out'], POINTER(POINTER(IMMDevice)), 'ppEndpoint')),
        ]

    def _get_audio_endpoint_volume():
        enumerator = CreateObject(CLSID_MMDeviceEnumerator, interface=IMMDeviceEnumerator)
        endpoint = enumerator.GetDefaultAudioEndpoint(0, 1) # eRender=0, eMultimedia=1
        ptr = endpoint.Activate(ctypes.byref(IID_IAudioEndpointVolume), CLSCTX_ALL, None)
        return ctypes.cast(ptr, POINTER(IAudioEndpointVolume))

except Exception as _e:
    _get_audio_endpoint_volume = None


# ══════════════════════════════════════════════════════════════════════════════
# WINDOWS LAPTOP DEVICE
# ══════════════════════════════════════════════════════════════════════════════

class LaptopDevice:
    """Windows OS automation."""

    name = "LAPTOP"

    def connect(self) -> bool:
        return True   # always connected

    def status(self) -> str:
        import psutil
        cpu = psutil.cpu_percent(interval=0.5)
        ram = psutil.virtual_memory().percent
        return f"Laptop OK — CPU {cpu:.0f}%  RAM {ram:.0f}%"

    # ── App control ──────────────────────────────────────────────────────────

    def launch_app(self, name: str) -> str:
        from automation.app_control import launch
        return launch(name)

    def close_app(self, name: str) -> str:
        """Force-kill a process by name."""
        try:
            subprocess.run(["taskkill", "/f", "/im", f"{name}.exe"],
                           capture_output=True, timeout=5)
            return f"Closed {name}."
        except Exception as exc:
            return f"Could not close {name}: {exc}"

    # ── Volume Control (pycaw) ────────────────────────────────────────────────

    def set_volume(self, percent: float) -> str:
        """Set master volume to exact percentage (0-100) using pycaw."""
        pct = max(0.0, min(100.0, float(percent)))
        try:
            import comtypes
            try:
                comtypes.CoInitialize()
            except Exception:
                pass
            from pycaw.pycaw import AudioUtilities
            devices = AudioUtilities.GetSpeakers()
            volume = devices.EndpointVolume
            volume.SetMasterVolumeLevelScalar(pct / 100.0, None)
            actual = volume.GetMasterVolumeLevelScalar() * 100.0
            return f"Volume set to {int(round(actual))}%."
        except Exception as e:
            logger.error(f"[LaptopDevice] pycaw set_volume error: {e}")
            return f"Could not set volume: {e}"
        finally:
            try:
                comtypes.CoUninitialize()
            except Exception:
                pass

    def volume_up(self, steps: int = 5) -> str:
        try:
            import comtypes
            try:
                comtypes.CoInitialize()
            except Exception:
                pass
            from pycaw.pycaw import AudioUtilities
            devices = AudioUtilities.GetSpeakers()
            volume = devices.EndpointVolume
            cur = volume.GetMasterVolumeLevelScalar()
            new_val = min(1.0, cur + (steps * 0.02))
            volume.SetMasterVolumeLevelScalar(new_val, None)
            return f"Volume increased to {int(round(new_val * 100))}%."
        except Exception as e:
            logger.error(f"[LaptopDevice] pycaw volume_up error: {e}")
            return f"Could not increase volume: {e}"
        finally:
            try:
                comtypes.CoUninitialize()
            except Exception:
                pass

    def volume_down(self, steps: int = 5) -> str:
        try:
            import comtypes
            try:
                comtypes.CoInitialize()
            except Exception:
                pass
            from pycaw.pycaw import AudioUtilities
            devices = AudioUtilities.GetSpeakers()
            volume = devices.EndpointVolume
            cur = volume.GetMasterVolumeLevelScalar()
            new_val = max(0.0, cur - (steps * 0.02))
            volume.SetMasterVolumeLevelScalar(new_val, None)
            return f"Volume decreased to {int(round(new_val * 100))}%."
        except Exception as e:
            logger.error(f"[LaptopDevice] pycaw volume_down error: {e}")
            return f"Could not decrease volume: {e}"
        finally:
            try:
                comtypes.CoUninitialize()
            except Exception:
                pass

    def mute(self) -> str:
        try:
            import comtypes
            try:
                comtypes.CoInitialize()
            except Exception:
                pass
            from pycaw.pycaw import AudioUtilities
            devices = AudioUtilities.GetSpeakers()
            volume = devices.EndpointVolume
            current_mute = volume.GetMute()
            new_mute = not bool(current_mute)
            volume.SetMute(new_mute, None)
            return "Volume muted." if new_mute else "Volume unmuted."
        except Exception as e:
            logger.error(f"[LaptopDevice] pycaw mute error: {e}")
            return f"Could not toggle mute: {e}"
        finally:
            try:
                comtypes.CoUninitialize()
            except Exception:
                pass

    # ── Screen / UI ──────────────────────────────────────────────────────────

    def screenshot(self, path: Optional[str] = None) -> str:
        try:
            import pyautogui
            if not path:
                path = os.path.join(
                    os.path.expanduser("~"), "Desktop",
                    f"jarvis_{int(time.time())}.png"
                )
            img = pyautogui.screenshot()
            img.save(path)
            return f"Screenshot saved: {path}"
        except Exception as e:
            return f"Screenshot failed: {e}"

    def lock(self) -> str:
        subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"])
        return "Screen locked."

    def type_text(self, text: str, press_enter: bool = False) -> str:
        try:
            import pyautogui
            time.sleep(0.3)
            pyautogui.write(text, interval=0.04)
            if press_enter:
                pyautogui.press("enter")
            return f"Typed: {text[:50]}"
        except Exception as e:
            return f"Type failed: {e}"

    # ── File system ──────────────────────────────────────────────────────────

    def open_file(self, path: str) -> str:
        try:
            os.startfile(path)
            return f"Opened {path}"
        except Exception as e:
            return f"Open failed: {e}"

    def read_file(self, path: str) -> str:
        try:
            return Path(path).read_text(encoding="utf-8")
        except Exception as e:
            return f"Read failed: {e}"

    def write_file(self, path: str, content: str) -> str:
        try:
            p = Path(path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
            return f"Written to {path}"
        except Exception as e:
            return f"Write failed: {e}"

    def search_files(self, query: str, directory: str = "~") -> List[str]:
        """Search for files matching a name pattern."""
        base = Path(directory).expanduser()
        try:
            results = list(base.rglob(f"*{query}*"))[:10]
            return [str(r) for r in results]
        except Exception:
            return []

    # ── Clipboard ────────────────────────────────────────────────────────────

    def get_clipboard(self) -> str:
        try:
            import pyperclip
            return pyperclip.paste()
        except Exception:
            return ""

    def set_clipboard(self, text: str) -> str:
        try:
            import pyperclip
            pyperclip.copy(text)
            return "Copied to clipboard."
        except Exception as e:
            return f"Clipboard error: {e}"

    # ── System power ─────────────────────────────────────────────────────────

    def shutdown(self, delay_sec: int = 30) -> str:
        subprocess.Popen(["shutdown", "/s", "/t", str(delay_sec)], shell=True)
        return f"Shutting down in {delay_sec} seconds."

    def restart(self, delay_sec: int = 30) -> str:
        subprocess.Popen(["shutdown", "/r", "/t", str(delay_sec)], shell=True)
        return f"Restarting in {delay_sec} seconds."

    def cancel_shutdown(self) -> str:
        subprocess.Popen(["shutdown", "/a"], shell=True)
        return "Shutdown cancelled."


# ══════════════════════════════════════════════════════════════════════════════
# ANDROID PHONE DEVICE (ADB)
# ══════════════════════════════════════════════════════════════════════════════

class AndroidDevice:
    """
    Android phone control via ADB.

    Capabilities:
      - Launch apps by package name
      - Send SMS (via ADB shell am broadcast)
      - WhatsApp message (via deep link + ADB)
      - Make phone calls
      - Open URLs in Chrome
      - Read notifications (root not required via accessibility)
      - Take screenshot on phone
      - Control volume / brightness
    """

    name = "ANDROID"

    # Common app package names
    PACKAGES = {
        "whatsapp":  "com.whatsapp",
        "telegram":  "org.telegram.messenger",
        "instagram": "com.instagram.android",
        "chrome":    "com.android.chrome",
        "youtube":   "com.google.android.youtube",
        "spotify":   "com.spotify.music",
        "camera":    "com.android.camera2",
        "settings":  "com.android.settings",
        "phone":     "com.android.dialer",
        "contacts":  "com.android.contacts",
        "messages":  "com.google.android.apps.messaging",
        "maps":      "com.google.android.apps.maps",
        "gmail":     "com.google.android.gm",
        "calendar":  "com.google.android.calendar",
        "calculator":"com.google.android.calculator",
        "clock":     "com.google.android.deskclock",
        "files":     "com.google.android.documentsui",
        "photos":    "com.google.android.apps.photos",
    }

    def __init__(self, ip: Optional[str] = None, port: int = 5555) -> None:
        """
        ip: phone IP for wireless ADB (None = use USB).
        port: ADB port (default 5555).
        """
        self._ip   = ip
        self._port = port
        self._connected = False

    def connect(self) -> bool:
        """Connect to device (USB or Wi-Fi ADB)."""
        adb = shutil.which("adb")
        if not adb:
            logger.warning("[Android] ADB not found in PATH. Phone control disabled.")
            return False
        try:
            if self._ip:
                r = subprocess.run(
                    [adb, "connect", f"{self._ip}:{self._port}"],
                    capture_output=True, text=True, timeout=8
                )
                ok = "connected" in r.stdout.lower() or "already" in r.stdout.lower()
            else:
                # Check USB device
                r = subprocess.run([adb, "devices"], capture_output=True, text=True, timeout=5)
                lines = [l for l in r.stdout.splitlines() if "\tdevice" in l]
                ok = len(lines) > 0

            self._connected = ok
            if ok:
                logger.info("[Android] Connected!")
            else:
                logger.warning("[Android] No device found. Connect phone via USB or set IP.")
            return ok
        except Exception as exc:
            logger.error("[Android] Connect error: %s", exc)
            return False

    def status(self) -> str:
        if not self._connected:
            return "Android: Not connected. Connect via USB or set phone IP."
        try:
            bat = self._shell("dumpsys battery | grep level").strip()
            return f"Android: Connected  {bat}"
        except Exception:
            return "Android: Connected"

    def _adb(self, *args, timeout: int = 10) -> str:
        """Run an adb command, return stdout."""
        adb = shutil.which("adb") or "adb"
        cmd = [adb] + list(args)
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            return (r.stdout + r.stderr).strip()
        except subprocess.TimeoutExpired:
            return "ADB command timed out."
        except Exception as ex:
            return f"ADB error: {ex}"

    def _shell(self, cmd: str, timeout: int = 8) -> str:
        """Run a shell command on the phone."""
        return self._adb("shell", cmd, timeout=timeout)

    def _require(self) -> bool:
        if not self._connected:
            logger.warning("[Android] Not connected. Cannot execute phone action.")
        return self._connected

    # ── App control ──────────────────────────────────────────────────────────

    def launch_app(self, app_name: str) -> str:
        if not self._require():
            return "Phone not connected."
        pkg = self.PACKAGES.get(app_name.lower(), app_name)
        result = self._shell(
            f"monkey -p {pkg} -c android.intent.category.LAUNCHER 1"
        )
        logger.info("[Android] Launch %s → %s", pkg, result[:60])
        return f"Opening {app_name} on phone."

    def open_url(self, url: str) -> str:
        if not self._require():
            return "Phone not connected."
        self._shell(f"am start -a android.intent.action.VIEW -d '{url}'")
        return f"Opening {url} on phone."

    # ── Messaging ────────────────────────────────────────────────────────────

    def send_whatsapp(self, contact: str, message: str,
                      phone_number: Optional[str] = None) -> str:
        """
        Send WhatsApp message.
        If phone_number is given, uses wa.me deep link (no contact lookup needed).
        Otherwise, opens WhatsApp and you must confirm manually.
        """
        if not self._require():
            return "Phone not connected."

        msg_encoded = message.replace(" ", "%20").replace("'", "%27")

        if phone_number:
            # Strip non-digits
            num = "".join(c for c in phone_number if c.isdigit())
            url = f"https://wa.me/{num}?text={msg_encoded}"
            self._shell(f"am start -a android.intent.action.VIEW -d '{url}'")
            logger.info("[Android] WhatsApp deep link: %s", url)
            return f"Opened WhatsApp message to {contact}. Tap Send to confirm."
        else:
            # Open WhatsApp search for contact name
            self.launch_app("whatsapp")
            time.sleep(2)
            # Try to use the search
            self._shell("input keyevent 84")   # KEYCODE_SEARCH
            time.sleep(0.5)
            self._shell(f"input text '{contact}'")
            time.sleep(1)
            logger.info("[Android] WhatsApp opened for %s. Manual send required.", contact)
            return (
                f"WhatsApp opened for {contact}. "
                "Please select the contact and send the message manually, "
                "or provide the phone number for automatic sending."
            )

    def send_sms(self, phone_number: str, message: str) -> str:
        """Send SMS via ADB intent."""
        if not self._require():
            return "Phone not connected."
        num = "".join(c for c in phone_number if c.isdigit() or c == "+")
        # Open default messaging app with pre-filled number and message
        url = f"sms:{num}?body={message.replace(' ', '%20')}"
        self._shell(f"am start -a android.intent.action.SENDTO -d '{url}'")
        return f"SMS draft opened for {phone_number}. Confirm to send."

    def send_telegram(self, username: str, message: str) -> str:
        """Open Telegram deep link for a username."""
        if not self._require():
            return "Phone not connected."
        clean = username.lstrip("@")
        url   = f"tg://resolve?domain={clean}"
        self._shell(f"am start -a android.intent.action.VIEW -d '{url}'")
        time.sleep(2)
        self._shell(f"input text '{message}'")
        return f"Telegram opened for @{clean}. Tap send."

    # ── Phone calls ──────────────────────────────────────────────────────────

    def make_call(self, phone_number: str) -> str:
        if not self._require():
            return "Phone not connected."
        num = "".join(c for c in phone_number if c.isdigit() or c in "+-()")
        self._shell(f"am start -a android.intent.action.CALL -d 'tel:{num}'")
        return f"Calling {phone_number}..."

    def dial(self, phone_number: str) -> str:
        """Dial without auto-calling (shows dial pad)."""
        if not self._require():
            return "Phone not connected."
        num = "".join(c for c in phone_number if c.isdigit() or c in "+")
        self._shell(f"am start -a android.intent.action.DIAL -d 'tel:{num}'")
        return f"Dialing {phone_number}..."

    def end_call(self) -> str:
        if not self._require():
            return "Phone not connected."
        self._shell("input keyevent 6")   # KEYCODE_ENDCALL
        return "Call ended."

    # ── Media / volume ────────────────────────────────────────────────────────

    def volume_up(self) -> str:
        if not self._require():
            return "Phone not connected."
        self._shell("input keyevent 24")
        return "Phone volume up."

    def volume_down(self) -> str:
        if not self._require():
            return "Phone not connected."
        self._shell("input keyevent 25")
        return "Phone volume down."

    def screenshot(self, save_path: Optional[str] = None) -> str:
        if not self._require():
            return "Phone not connected."
        remote = "/sdcard/jarvis_shot.png"
        self._shell(f"screencap -p {remote}")
        if save_path:
            self._adb("pull", remote, save_path)
            return f"Phone screenshot saved to {save_path}"
        return "Phone screenshot taken at /sdcard/jarvis_shot.png"

    # ── Input ────────────────────────────────────────────────────────────────

    def swipe_up(self) -> str:
        if not self._require():
            return "Phone not connected."
        self._shell("input swipe 500 1500 500 500 300")
        return "Swiped up."

    def tap(self, x: int, y: int) -> str:
        if not self._require():
            return "Phone not connected."
        self._shell(f"input tap {x} {y}")
        return f"Tapped ({x}, {y})."

    def press_back(self) -> str:
        if not self._require():
            return "Phone not connected."
        self._shell("input keyevent 4")
        return "Back pressed."

    def press_home(self) -> str:
        if not self._require():
            return "Phone not connected."
        self._shell("input keyevent 3")
        return "Home pressed."


# ══════════════════════════════════════════════════════════════════════════════
# BROWSER DEVICE
# ══════════════════════════════════════════════════════════════════════════════

class BrowserDevice:
    """Thin wrapper around automation/browser_control.py."""

    name = "BROWSER"

    def connect(self) -> bool:
        return True

    def status(self) -> str:
        try:
            from automation.browser_control import current_url
            url = current_url()
            return f"Browser: {url}"
        except Exception:
            return "Browser: Idle"

    def open(self, url: str) -> str:
        from automation.browser_control import open_url
        return open_url(url)

    def search_google(self, query: str) -> str:
        from automation.browser_control import google_search
        return google_search(query)

    def play_youtube(self, query: str) -> str:
        from automation.browser_control import youtube_play
        return youtube_play(query)

    def type_text(self, text: str, press_enter: bool = True) -> str:
        from automation.browser_control import type_in_page
        return type_in_page(text, press_enter)

    def close(self) -> str:
        from automation.browser_control import close_browser
        return close_browser()


# ══════════════════════════════════════════════════════════════════════════════
# UNIFIED DEVICE MANAGER
# ══════════════════════════════════════════════════════════════════════════════

class DeviceManager:
    """
    Single entry-point to all connected devices.

    Usage:
        dm = DeviceManager(phone_ip="192.168.1.10")
        dm.connect_all()
        dm.phone.send_whatsapp("Arun", "I'll call later")
        dm.laptop.volume_up()
    """

    def __init__(self, phone_ip: Optional[str] = None, phone_port: int = 5555) -> None:
        self.laptop  = LaptopDevice()
        self.phone   = AndroidDevice(ip=phone_ip, port=phone_port)
        self.browser = BrowserDevice()
        self._devices = [self.laptop, self.phone, self.browser]

    def connect_all(self) -> Dict[str, bool]:
        results = {}
        for dev in self._devices:
            try:
                ok = dev.connect()
                results[dev.name] = ok
                status = "OK" if ok else "OFFLINE"
                print(f"  [DEVICE] {dev.name:<12} {status}", flush=True)
            except Exception as exc:
                results[dev.name] = False
                logger.error("[DeviceManager] %s connect error: %s", dev.name, exc)
        return results

    def status_all(self) -> str:
        lines = []
        for dev in self._devices:
            try:
                lines.append(f"  {dev.name}: {dev.status()}")
            except Exception as exc:
                lines.append(f"  {dev.name}: ERROR — {exc}")
        return "\n".join(lines)

    def phone_available(self) -> bool:
        return self.phone._connected


from typing import Dict

__all__ = ["DeviceManager", "LaptopDevice", "AndroidDevice", "BrowserDevice"]
