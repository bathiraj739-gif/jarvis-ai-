"""Tool registry: maps intent domains to real executable functions.

This is the bridge between the brain's IntentAgent (which classifies user
requests into domains like 'search', 'weather', 'system') and the actual
smart_tasks / actions modules that perform real work.

Each tool is registered with:
- A domain name (matches IntentAgent's target_domain)
- A human-readable description
- A callable that takes a dict of parameters and returns a string result
- A list of keyword triggers for fallback matching
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class ToolDefinition:
    """Describes a single executable tool."""
    domain: str
    name: str
    description: str
    execute: Callable[[Dict[str, Any]], str]
    keywords: List[str] = field(default_factory=list)
    requires_api_key: Optional[str] = None


class ToolRegistry:
    """Central registry of all available tools for the brain."""

    def __init__(self) -> None:
        self._tools: Dict[str, ToolDefinition] = {}
        self._keyword_index: Dict[str, str] = {}  # keyword -> domain
        self._register_builtin_tools()

    def register(self, tool: ToolDefinition) -> None:
        """Register a tool definition."""
        self._tools[tool.domain] = tool
        for kw in tool.keywords:
            self._keyword_index[kw.lower()] = tool.domain
        logger.info("Registered tool: %s (%s)", tool.name, tool.domain)

    def get_by_domain(self, domain: str) -> Optional[ToolDefinition]:
        """Get a tool by its domain name."""
        return self._tools.get(domain)

    def find_by_keywords(self, text: str) -> Optional[ToolDefinition]:
        """Find a tool by matching keywords against user text."""
        text_lower = text.lower()
        for keyword, domain in self._keyword_index.items():
            if keyword in text_lower:
                return self._tools.get(domain)
        return None

    def list_tools(self) -> List[Dict[str, str]]:
        """Return descriptions of all registered tools (for LLM context)."""
        return [
            {"domain": t.domain, "name": t.name, "description": t.description}
            for t in self._tools.values()
        ]

    def execute_tool(self, domain: str, parameters: Dict[str, Any]) -> Optional[str]:
        """Execute a tool by domain. Returns result string or None on failure."""
        tool = self._tools.get(domain)
        if not tool:
            return None
        try:
            result = tool.execute(parameters)
            logger.info("Tool '%s' executed successfully", tool.name)
            return result
        except Exception as e:
            logger.error("Tool '%s' failed: %s", tool.name, e)
            return f"Tool '{tool.name}' encountered an error: {e}"

    # ------------------------------------------------------------------
    # Built-in tool registrations
    # ------------------------------------------------------------------

    def _register_builtin_tools(self) -> None:
        """Register all smart_tasks and actions as tools."""

        # --- Web Search ---
        self.register(ToolDefinition(
            domain="search",
            name="Web Search",
            description="Search the web using SerpAPI and summarize results with AI",
            execute=self._tool_web_search,
            keywords=["search", "google", "look up", "find online", "web search", "search the web"],
            requires_api_key="SERPAPI_API_KEY",
        ))

        # --- Weather ---
        self.register(ToolDefinition(
            domain="weather",
            name="Weather Report",
            description="Get current weather for any city using OpenWeatherMap",
            execute=self._tool_weather,
            keywords=["weather", "temperature", "forecast", "rain", "sunny", "hot", "cold"],
            requires_api_key="OPENWEATHER_API_KEY",
        ))

        # --- News ---
        self.register(ToolDefinition(
            domain="news",
            name="News Updates",
            description="Get top news headlines from NewsAPI",
            execute=self._tool_news,
            keywords=["news", "headlines", "latest news", "what's happening", "current events"],
            requires_api_key="NEWSAPI_API_KEY",
        ))

        # --- System Status ---
        self.register(ToolDefinition(
            domain="system",
            name="System Status",
            description="Get CPU, RAM, battery status of this computer",
            execute=self._tool_system_status,
            keywords=["system", "cpu", "ram", "battery", "system status", "memory usage",
                       "how much battery", "computer status"],
        ))

        # --- Open Application ---
        self.register(ToolDefinition(
            domain="open_app",
            name="Open Application",
            description="Open an application, URL, or program on this computer",
            execute=self._tool_open_app,
            keywords=["open", "launch", "start", "run app"],
        ))

        # --- Close Application ---
        self.register(ToolDefinition(
            domain="close_app",
            name="Close Application",
            description="Close or kill a running application by name",
            execute=self._tool_close_app,
            keywords=["close", "kill", "stop", "quit", "terminate"],
        ))

        # --- Screenshot ---
        self.register(ToolDefinition(
            domain="screenshot",
            name="Take Screenshot",
            description="Capture a screenshot of the current screen",
            execute=self._tool_screenshot,
            keywords=["screenshot", "screen capture", "capture screen", "take a picture of screen"],
        ))

        # --- File Creation (PDF/Word/Excel) ---
        self.register(ToolDefinition(
            domain="create_file",
            name="Create Document",
            description="Create PDF, Word, or Excel documents",
            execute=self._tool_create_file,
            keywords=["create file", "make pdf", "create pdf", "make document",
                       "create word", "create excel", "make spreadsheet"],
        ))

        # --- Open URL ---
        self.register(ToolDefinition(
            domain="open_url",
            name="Open URL",
            description="Open a URL in the default web browser",
            execute=self._tool_open_url,
            keywords=["open url", "go to website", "browse to", "visit"],
        ))

        # --- Translation ---
        self.register(ToolDefinition(
            domain="translate",
            name="Translate Text",
            description="Translate text between languages (Tamil/English)",
            execute=self._tool_translate,
            keywords=["translate", "translation", "tamil", "convert language"],
            requires_api_key="GOOGLE_TRANSLATE_API_KEY",
        ))

        # --- Time/Date ---
        self.register(ToolDefinition(
            domain="time",
            name="Current Time",
            description="Get the current date and time",
            execute=self._tool_time,
            keywords=["time", "date", "what time", "what day", "today", "current time"],
        ))

    # ------------------------------------------------------------------
    # Tool implementations (wrappers around smart_tasks / actions)
    # ------------------------------------------------------------------

    @staticmethod
    def _tool_web_search(params: Dict[str, Any]) -> str:
        try:
            from smart_tasks.web_search import web_search
            query = params.get("query", params.get("utterance", ""))
            if not query:
                return "I need a search query. What should I look up?"
            result = web_search(query, num_results=5)
            return result.summary
        except Exception as e:
            return f"Web search failed: {e}"

    @staticmethod
    def _tool_weather(params: Dict[str, Any]) -> str:
        try:
            from smart_tasks.weather import get_weather_by_city
            city = params.get("city", params.get("location", ""))
            if not city:
                # Try to extract city from utterance
                utterance = params.get("utterance", "")
                # Simple extraction: look for "in <city>" pattern
                words = utterance.lower().split()
                if "in" in words:
                    idx = words.index("in")
                    if idx + 1 < len(words):
                        city = " ".join(words[idx + 1:])
                if not city:
                    city = "Chennai"  # Default city
            info = get_weather_by_city(city)
            return (
                f"Weather in {info.location}: {info.description}. "
                f"Temperature: {info.temperature_c}°C (feels like {info.feels_like_c}°C). "
                f"Humidity: {info.humidity}%. Wind: {info.wind_speed_mps} m/s."
            )
        except Exception as e:
            return f"Weather lookup failed: {e}"

    @staticmethod
    def _tool_news(params: Dict[str, Any]) -> str:
        try:
            from smart_tasks.news import get_top_headlines
            country = params.get("country", "in")  # India default
            category = params.get("category")
            articles = get_top_headlines(country=country, category=category, limit=5)
            if not articles:
                return "No news articles found."
            lines = [f"Top {len(articles)} headlines:"]
            for i, art in enumerate(articles, 1):
                lines.append(f"{i}. {art.title} — {art.source}")
                if art.description:
                    lines.append(f"   {art.description[:100]}")
            return "\n".join(lines)
        except Exception as e:
            return f"News fetch failed: {e}"

    @staticmethod
    def _tool_system_status(params: Dict[str, Any]) -> str:
        try:
            from actions.laptop_control import get_system_status
            status = get_system_status()
            parts = [
                f"CPU: {status.cpu_percent}%",
                f"RAM: {status.ram_percent}% ({status.total_ram_gb:.1f} GB total)",
            ]
            if status.battery_percent is not None:
                plug_status = "plugged in" if status.battery_plugged else "on battery"
                parts.append(f"Battery: {status.battery_percent}% ({plug_status})")
            return "System status — " + ", ".join(parts)
        except Exception as e:
            return f"System status check failed: {e}"

    @staticmethod
    def _tool_open_app(params: Dict[str, Any]) -> str:
        try:
            from actions.laptop_control import open_application
            app_name = params.get("app", params.get("application", ""))
            if not app_name:
                utterance = params.get("utterance", "")
                words = utterance.lower().split()
                if "open" in words:
                    idx = words.index("open")
                    if idx + 1 < len(words):
                        app_name = " ".join(words[idx + 1:])
            if not app_name:
                return "Which application should I open?"
            open_application(app_name)
            return f"Opened {app_name} successfully."
        except Exception as e:
            return f"Failed to open application: {e}"

    @staticmethod
    def _tool_close_app(params: Dict[str, Any]) -> str:
        try:
            from actions.laptop_control import close_application_by_name
            app_name = params.get("app", params.get("application", ""))
            if not app_name:
                utterance = params.get("utterance", "")
                words = utterance.lower().split()
                for trigger in ["close", "kill", "stop", "quit"]:
                    if trigger in words:
                        idx = words.index(trigger)
                        if idx + 1 < len(words):
                            app_name = " ".join(words[idx + 1:])
                            break
            if not app_name:
                return "Which application should I close?"
            close_application_by_name(app_name)
            return f"Closed {app_name} successfully."
        except Exception as e:
            return f"Failed to close application: {e}"

    @staticmethod
    def _tool_screenshot(params: Dict[str, Any]) -> str:
        try:
            from actions.laptop_control import take_screenshot
            from pathlib import Path
            import time
            output = Path(f"screenshot_{int(time.time())}.png")
            take_screenshot(output)
            return f"Screenshot saved to {output.absolute()}"
        except Exception as e:
            return f"Screenshot failed: {e}"

    @staticmethod
    def _tool_create_file(params: Dict[str, Any]) -> str:
        try:
            from pathlib import Path
            file_type = params.get("type", "txt").lower()
            filename = params.get("filename", params.get("name", "untitled"))
            content = params.get("content", "")

            if file_type == "pdf":
                from smart_tasks.file_creator import create_pdf
                path = Path(f"{filename}.pdf")
                lines = content.split("\n") if content else ["Created by JARVIS"]
                create_pdf(path, lines)
            elif file_type in ("doc", "docx", "word"):
                from smart_tasks.file_creator import create_word_doc
                path = Path(f"{filename}.docx")
                paragraphs = content.split("\n") if content else ["Created by JARVIS"]
                create_word_doc(path, paragraphs)
            elif file_type in ("xls", "xlsx", "excel"):
                from smart_tasks.file_creator import create_excel_sheet
                path = Path(f"{filename}.xlsx")
                create_excel_sheet(path, ["Column 1"], [["Data"]])
            else:
                from actions.laptop_control import create_file
                path = Path(f"{filename}.{file_type}")
                create_file(path, content or "Created by JARVIS")

            return f"File created: {path.absolute()}"
        except Exception as e:
            return f"File creation failed: {e}"

    @staticmethod
    def _tool_open_url(params: Dict[str, Any]) -> str:
        try:
            from actions.laptop_control import open_url
            url = params.get("url", "")
            if not url:
                utterance = params.get("utterance", "")
                # Try to find URL-like strings
                for word in utterance.split():
                    if "." in word and ("http" in word or "www" in word or ".com" in word):
                        url = word if word.startswith("http") else f"https://{word}"
                        break
            if not url:
                return "What URL should I open?"
            open_url(url)
            return f"Opened {url} in your browser."
        except Exception as e:
            return f"Failed to open URL: {e}"

    @staticmethod
    def _tool_translate(params: Dict[str, Any]) -> str:
        try:
            from smart_tasks.translator import translate_text
            text = params.get("text", params.get("utterance", ""))
            target = params.get("target_language", "en")
            if not text:
                return "What text should I translate?"
            result = translate_text(text, target_language=target)
            return f"Translation ({result.source_language} → {result.target_language}): {result.translated_text}"
        except Exception as e:
            return f"Translation failed: {e}"

    @staticmethod
    def _tool_time(params: Dict[str, Any]) -> str:
        from datetime import datetime
        now = datetime.now()
        return f"Current date and time: {now.strftime('%A, %B %d, %Y at %I:%M %p')}"


__all__ = ["ToolRegistry", "ToolDefinition"]
