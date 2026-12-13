"""JARVIS Execution Service.
Unified command execution orchestrator connecting CommandRouter,
AppLauncher, BrowserController, CalculatorEngine, and DeviceManager.
"""

import logging
import time
from typing import Dict, Any, Optional, Tuple

from .command_router import CommandRouter, CommandIntent, ParsedCommand, get_command_router
from .app_launcher import AppLauncher, get_app_launcher
from .browser_controller import BrowserController, get_browser_controller
from .calculator import CalculatorEngine, get_calculator_engine

logger = logging.getLogger("JARVIS.ExecutionService")


class ExecutionService:
    """Coordinates parsing and actual execution of Windows desktop automation commands."""

    def __init__(
        self,
        router: Optional[CommandRouter] = None,
        launcher: Optional[AppLauncher] = None,
        browser: Optional[BrowserController] = None,
        calculator: Optional[CalculatorEngine] = None,
    ):
        self.router = router or get_command_router()
        self.launcher = launcher or get_app_launcher()
        self.browser = browser or get_browser_controller()
        self.calculator = calculator or get_calculator_engine()

    def execute_command(self, command: str, user_id: str = "default_user") -> Dict[str, Any]:
        """
        Parse command, execute real action, and return unified execution response.
        """
        raw_cmd = command.strip()
        logger.info("[ExecutionService] Received command: %r (user: %s)", raw_cmd, user_id)

        if not raw_cmd:
            return {
                "success": False,
                "intent": CommandIntent.UNKNOWN_COMMAND.value,
                "message": "Empty command provided.",
                "action": "none",
                "target": "",
                "spoken_response": "I didn't hear a command, Sir.",
            }

        parsed: ParsedCommand = self.router.route(raw_cmd)
        logger.info("[ExecutionService] Routed intent: %s (action: %s, target: %s)",
                    parsed.intent.value, parsed.action, parsed.target)

        # ── 1. OPEN_APPLICATION ──────────────────────────────────────────────
        if parsed.intent == CommandIntent.OPEN_APPLICATION:
            app_target = parsed.target or raw_cmd
            success, msg, action, target = self.launcher.launch(app_target)
            return {
                "success": success,
                "intent": parsed.intent.value,
                "message": msg,
                "action": action,
                "target": target,
                "spoken_response": msg,
            }

        # ── 2. OPEN_WEBSITE ──────────────────────────────────────────────────
        if parsed.intent == CommandIntent.OPEN_WEBSITE:
            if parsed.action == "search_web":
                query = parsed.query or raw_cmd
                success, msg, target = self.browser.search_google(query)
            else:
                site_target = parsed.target or raw_cmd
                url = parsed.extra.get("url")
                if url:
                    success, msg, target = self.browser.open_url(url, site_name=site_target)
                else:
                    success, msg, target = self.browser.open_website(site_target)

            return {
                "success": success,
                "intent": parsed.intent.value,
                "message": msg,
                "action": parsed.action,
                "target": target,
                "spoken_response": msg,
            }

        # ── 3. CALCULATE ─────────────────────────────────────────────────────
        if parsed.intent == CommandIntent.CALCULATE:
            calc_query = parsed.query or raw_cmd
            success, msg, val, spoken = self.calculator.calculate(calc_query)
            return {
                "success": success,
                "intent": parsed.intent.value,
                "message": msg,
                "result": val,
                "action": "calculate",
                "target": "math_engine",
                "spoken_response": spoken,
            }

        # ── 4. SYSTEM_COMMAND ────────────────────────────────────────────────
        if parsed.intent == CommandIntent.SYSTEM_COMMAND:
            return self._handle_system_command(parsed)

        # ── 5. GENERAL_CONVERSATION / UNKNOWN_COMMAND ────────────────────────
        return self._handle_conversation(parsed, raw_cmd)

    def _handle_system_command(self, parsed: ParsedCommand) -> Dict[str, Any]:
        """Execute system commands like volume, lock screen, screenshot."""
        from device_manager import DeviceManager
        dm = DeviceManager()
        action = parsed.action
        success = True
        msg = "Command executed, Sir."

        try:
            if action == "set_volume":
                pct = float(parsed.target or "50")
                msg = dm.laptop.set_volume(pct)
            elif action == "volume_up":
                msg = dm.laptop.volume_up()
            elif action == "volume_down":
                msg = dm.laptop.volume_down()
            elif action == "mute":
                msg = dm.laptop.mute()
            elif action == "lock_screen":
                msg = dm.laptop.lock()
            elif action == "take_screenshot":
                msg = dm.laptop.screenshot()
            elif action == "system_status":
                msg = dm.laptop.status()
            else:
                success = False
                msg = f"Unknown system command: {action}"
        except Exception as e:
            logger.error("[ExecutionService] System action '%s' failed: %s", action, e)
            success = False
            msg = f"System command failed: {e}"

        return {
            "success": success,
            "intent": parsed.intent.value,
            "message": msg,
            "action": action,
            "target": str(parsed.target or "system"),
            "spoken_response": msg,
        }

    def _handle_conversation(self, parsed: ParsedCommand, raw_cmd: str) -> Dict[str, Any]:
        """Delegate conversational phrases to JARVIS Brain or polite responses."""
        from backend.services.jarvis_service import jarvis_core
        try:
            # Route to jarvis core LLM
            from intent_parser import IntentResult
            intent_res = IntentResult(intent="llm_chat", raw=raw_cmd, confidence=0.7)
            decision = jarvis_core.brain.decide(intent_res, raw_cmd, memory=jarvis_core.memory)
            reply = decision.response or "I am listening and ready for your command, Sir."
            if jarvis_core.personality:
                reply = jarvis_core.personality.wrap(reply)
            return {
                "success": True,
                "intent": parsed.intent.value,
                "message": reply,
                "action": "conversation",
                "target": "assistant",
                "spoken_response": reply,
            }
        except Exception as e:
            logger.debug("Brain chat failed: %s", e)
            reply = "I am online and ready to execute your desktop commands, Sir."
            return {
                "success": True,
                "intent": parsed.intent.value,
                "message": reply,
                "action": "conversation",
                "target": "assistant",
                "spoken_response": reply,
            }


_GLOBAL_EXEC_SERVICE: Optional[ExecutionService] = None

def get_execution_service() -> ExecutionService:
    global _GLOBAL_EXEC_SERVICE
    if _GLOBAL_EXEC_SERVICE is None:
        _GLOBAL_EXEC_SERVICE = ExecutionService()
    return _GLOBAL_EXEC_SERVICE
