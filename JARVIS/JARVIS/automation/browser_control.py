"""
JARVIS Browser Automation — Full Workflow Engine
=================================================
Uses Playwright (persistent browser state) for:
- Opening any URL
- YouTube: search + auto-click first video (play songs)
- ChatGPT: open + type message
- Google search
- Typing, clicking, scrolling
- Taking screenshots of pages

Browser stays open across commands (persistent context).
"""

import logging, time, urllib.parse, io, os, subprocess
from typing import Optional

logger = logging.getLogger("JARVIS.Browser")

# Persistent browser state — lives across commands
_pw   = None
_br   = None
_ctx  = None
_page = None
_playwright_available = None


def _is_playwright_ready() -> bool:
    global _playwright_available
    if _playwright_available is not None:
        return _playwright_available
    try:
        import playwright
        ms_pw = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ms-playwright')
        _playwright_available = os.path.exists(ms_pw) and bool(os.listdir(ms_pw))
    except Exception:
        _playwright_available = False
    return _playwright_available


def _alive() -> bool:
    """Check if browser page is still alive."""
    global _page
    if _page is None:
        return False
    try:
        _page.title()
        return True
    except Exception:
        _page = None
        return False


def _ensure() -> "Page":
    """Get current page, launching browser if needed."""
    global _pw, _br, _ctx, _page
    if _alive():
        return _page

    logger.info("[BROWSER] Launching Chromium...")
    from playwright.sync_api import sync_playwright
    _pw   = sync_playwright().start()
    _br   = _pw.chromium.launch(
        headless=False,
        args=["--start-maximized", "--disable-infobars"]
    )
    _ctx  = _br.new_context(
        viewport={"width": 1366, "height": 768},
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    )
    _page = _ctx.new_page()
    logger.info("[BROWSER] Launched successfully.")
    return _page


def open_url(url: str) -> str:
    """Explicitly open a URL in Chrome only. Never webbrowser.open or os.startfile."""
    if not url.startswith("http"):
        url = "https://" + url

    from automation.app_control import launch_chrome
    success, msg = launch_chrome(url=url)
    return msg


def google_search(query: str) -> str:
    """Search Google explicitly in Chrome using urllib.parse.quote_plus."""
    import urllib.parse
    q_clean = query.strip()
    
    # Requirement 5: "search for news" opens https://news.google.com
    lower_q = q_clean.lower()
    if lower_q in ("news", "news in chrome", "for news", "for news in chrome",
                   "search for news", "search for news in chrome", "google news"):
        logger.info("[Browser] Routing news search to https://news.google.com in Chrome")
        return open_url("https://news.google.com")

    encoded = urllib.parse.quote_plus(q_clean)
    url = f"https://www.google.com/search?q={encoded}"
    return open_url(url)


def youtube_search(query: str) -> str:
    """Open YouTube search results in Chrome."""
    import urllib.parse
    encoded = urllib.parse.quote_plus(query.strip())
    url = f"https://www.youtube.com/results?search_query={encoded}"
    return open_url(url)


def youtube_play(query: str) -> str:
    """
    Full workflow:
    1. Open YouTube search
    2. Wait for results
    3. Click the FIRST video thumbnail
    4. Wait for video to start playing
    """
    try:
        pg = _ensure()
        url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
        logger.info(f"[YT] Searching: {url}")
        pg.goto(url, wait_until="domcontentloaded", timeout=20000)
        time.sleep(2)

        # Click first video result (not ad, not short)
        selectors = [
            "ytd-video-renderer #video-title",
            "a#video-title",
            "ytd-video-renderer a",
            "#contents ytd-video-renderer:first-child a"
        ]
        clicked = False
        for sel in selectors:
            try:
                el = pg.locator(sel).first
                if el.is_visible(timeout=3000):
                    video_title = el.text_content() or query
                    el.click()
                    time.sleep(1.5)
                    # Dismiss sign-in popup if present
                    try:
                        pg.locator("button[aria-label='Dismiss']").click(timeout=2000)
                    except Exception:
                        pass
                    # Wait for video to load
                    pg.wait_for_selector("video", timeout=10000)
                    clicked = True
                    logger.info(f"[YT] Playing: {video_title.strip()}")
                    return f"Playing: {video_title.strip()[:60]}"
            except Exception:
                continue

        if not clicked:
            return f"YouTube search opened for '{query}', click a video to play."
    except Exception as e:
        logger.error(f"youtube_play: {e}")
        youtube_search(query)
        return f"YouTube search opened for '{query}'"


def open_chatgpt() -> str:
    """Open ChatGPT and wait for it to load."""
    try:
        pg = _ensure()
        pg.goto("https://chatgpt.com", wait_until="domcontentloaded", timeout=20000)
        time.sleep(2)
        return "ChatGPT is open, Sir."
    except Exception as e:
        import webbrowser; webbrowser.open("https://chatgpt.com")
        return "Opening ChatGPT in browser."


def type_in_page(text: str, press_enter: bool = True) -> str:
    """
    Type text into the currently active browser input field.
    Tries multiple selector strategies.
    """
    try:
        pg = _ensure()
        # Strategy 1: textarea (ChatGPT, Claude, etc.)
        selectors = [
            "div[contenteditable='true'][data-id]",   # ChatGPT new
            "textarea[placeholder*='message' i]",
            "textarea[placeholder*='send' i]",
            "textarea[data-testid]",
            "div[contenteditable='true']",
            "textarea",
            "input[type='text'][placeholder*='search' i]",
            "input[type='search']",
            "input[type='text']",
        ]
        for sel in selectors:
            try:
                el = pg.locator(sel).first
                if el.is_visible(timeout=1500):
                    el.click()
                    time.sleep(0.2)
                    el.fill(text)
                    if press_enter:
                        time.sleep(0.3)
                        pg.keyboard.press("Enter")
                    return f"Typed: {text}"
            except Exception:
                continue

        # Fallback: pyautogui
        try:
            import pyautogui as pg2
            time.sleep(0.5)
            pg2.write(text, interval=0.04)
            if press_enter:
                pg2.press('enter')
            return f"Typed: {text}"
        except Exception:
            pass

        return "Could not find a text input on this page."
    except Exception as e:
        logger.error(f"type_in_page: {e}")
        return f"Typing failed: {e}"


def click_text(text: str) -> str:
    """Click an element by visible text."""
    try:
        pg = _ensure()
        pg.get_by_text(text, exact=False).first.click()
        return f"Clicked '{text}'"
    except Exception as e:
        return f"Couldn't click '{text}': {e}"


def scroll(direction: str = "down") -> str:
    try:
        pg = _ensure()
        if direction == "down":
            pg.keyboard.press("PageDown")
        else:
            pg.keyboard.press("PageUp")
        return f"Scrolled {direction}."
    except Exception:
        return f"Could not scroll."


def get_page_text() -> str:
    """Extract main text content from current page (for reading)."""
    try:
        pg = _ensure()
        return pg.inner_text("body")[:2000]
    except Exception:
        return "Could not read page."


def close_browser() -> str:
    global _pw, _br, _ctx, _page
    try:
        if _br: _br.close()
        if _pw: _pw.stop()
    except Exception:
        pass
    _pw = _br = _ctx = _page = None
    return "Browser closed."


def current_url() -> str:
    try:
        if _page: return _page.url
    except Exception:
        pass
    return "No browser open."
