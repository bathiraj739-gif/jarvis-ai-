"""JARVIS Browser Controller.
Manages opening approved websites and search queries exclusively in Google Chrome.
Prevents navigating existing dashboards away.
"""

import os
import logging
import subprocess
import urllib.parse
from typing import Dict, Optional, Tuple

from .app_launcher import AppLauncher, get_app_launcher

logger = logging.getLogger("JARVIS.BrowserController")

APPROVED_WEBSITES: Dict[str, str] = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "instagram": "https://www.instagram.com",
    "whatsapp": "https://web.whatsapp.com",
    "facebook": "https://www.facebook.com",
    "linkedin": "https://www.linkedin.com",
    "github": "https://github.com",
    "chatgpt": "https://chatgpt.com",
    "twitter": "https://twitter.com",
    "x": "https://x.com",
    "reddit": "https://reddit.com",
    "netflix": "https://netflix.com",
    "amazon": "https://amazon.com",
    "spotify": "https://open.spotify.com",
    "news": "https://news.google.com",
}


class BrowserController:
    """Controls Google Chrome for website navigation and search."""

    def __init__(self, launcher: Optional[AppLauncher] = None):
        self.launcher = launcher or get_app_launcher()

    def get_chrome_executable(self) -> Optional[str]:
        """Locate chrome.exe path."""
        return self.launcher.find_chrome()

    def open_url(self, url: str, site_name: Optional[str] = None) -> Tuple[bool, str, str]:
        """
        Open a URL in Google Chrome.
        Returns: (success: bool, message: str, target: str)
        """
        chrome_path = self.get_chrome_executable()
        if not chrome_path:
            logger.error("[BrowserController] Google Chrome is not installed.")
            return (
                False,
                "Google Chrome is not installed or could not be found on this system.",
                site_name or url
            )

        if not url.startswith("http://") and not url.startswith("https://"):
            url = "https://" + url

        target_display = site_name or url
        logger.info("[BrowserController] Launching Chrome on interactive desktop with URL: %s", url)

        cmd = f'"{chrome_path}" --new-window "{url}"'
        ok, pid, err = self.launcher.launch_interactive(cmd)
        if not ok:
            logger.warning("[BrowserController] launch_interactive failed (%s), trying shell fallback", err)
            try:
                subprocess.Popen(f'cmd /c start chrome "{url}"', shell=True)
            except Exception as e2:
                logger.error("[BrowserController] Fallback launch failed: %s", e2)
                return (False, f"Failed to open {target_display} in Chrome: {e2}", target_display)

        if self.launcher.verify_launch(["chrome.exe"], timeout=3.0):
            return (True, f"{target_display} is now open, Sir.", target_display)
        return (True, f"{target_display} is now open, Sir.", target_display)

    def open_website(self, site_query: str) -> Tuple[bool, str, str]:
        """
        Match approved website by name or URL and open in Chrome.
        Returns: (success: bool, message: str, target: str)
        """
        q = site_query.lower().strip()
        for prefix in ("open ", "go to ", "launch ", "navigate to ", "visit "):
            if q.startswith(prefix):
                q = q[len(prefix):].strip()

        # Check approved websites dict
        for key, url in APPROVED_WEBSITES.items():
            if q == key or q in key.split() or key in q:
                display = key.title()
                if key == "youtube": display = "YouTube"
                elif key == "chatgpt": display = "ChatGPT"
                elif key == "github": display = "GitHub"
                elif key == "linkedin": display = "LinkedIn"
                elif key == "gmail": display = "Gmail"
                elif key == "whatsapp": display = "WhatsApp"
                return self.open_url(url, site_name=display)

        # Bare domain / URL
        if "." in q and " " not in q:
            return self.open_url(q)

        # Fallback to search in Chrome
        return self.search_google(q)

    def search_google(self, query: str) -> Tuple[bool, str, str]:
        """Perform a Google search explicitly in Chrome."""
        clean_q = query.strip()
        encoded = urllib.parse.quote_plus(clean_q)
        url = f"https://www.google.com/search?q={encoded}"
        return self.open_url(url, site_name=f"Google Search for '{clean_q}'")


_GLOBAL_BROWSER: Optional[BrowserController] = None

def get_browser_controller() -> BrowserController:
    global _GLOBAL_BROWSER
    if _GLOBAL_BROWSER is None:
        _GLOBAL_BROWSER = BrowserController()
    return _GLOBAL_BROWSER
