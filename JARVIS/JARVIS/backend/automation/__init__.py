"""JARVIS Backend Automation Package.
Provides real desktop application launching, browser automation, mathematical calculation,
and intent command routing for Windows desktop control.
"""

from .app_registry import AppRegistry, get_app_registry
from .app_launcher import AppLauncher, get_app_launcher
from .browser_controller import BrowserController, get_browser_controller
from .calculator import CalculatorEngine, get_calculator_engine
from .command_router import CommandRouter, CommandIntent, ParsedCommand, get_command_router
from .execution_service import ExecutionService, get_execution_service

__all__ = [
    "AppRegistry",
    "get_app_registry",
    "AppLauncher",
    "get_app_launcher",
    "BrowserController",
    "get_browser_controller",
    "CalculatorEngine",
    "get_calculator_engine",
    "CommandRouter",
    "CommandIntent",
    "ParsedCommand",
    "get_command_router",
    "ExecutionService",
    "get_execution_service",
]
