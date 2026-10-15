"""Tool agent: selects and executes the right tools for JARVIS.

The ToolAgent follows a 3-tier execution strategy:
1. **Built-in tools** (smart_tasks + actions) via the ToolRegistry
2. **Plugins** via the PluginLoader
3. **LLM-only response** as fallback

The agent uses the intent's target_domain to find the right tool,
with keyword-based fallback matching against the user's utterance.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional

from .groq_agent import GroqAgent
from .intent_agent import IntentResult
from .message_bus import Message, MessageBus
from .tool_registry import ToolRegistry

logger = logging.getLogger(__name__)


@dataclass
class ToolResult:
    """Result of running a tool or falling back to LLM-only answer."""

    content: str
    used_tool: bool
    tool_name: Optional[str] = None


TOOL_SYSTEM_PROMPT = """You are JARVIS, a helpful AI assistant modeled after Tony Stark's JARVIS.

You receive:
- The user's utterance
- A high-level intent and plan steps
- A list of available tools you can request

Your job is to give a concise, helpful, and natural-sounding response.
If you need to respond with data from a tool execution, present it clearly.
Keep your tone professional but friendly — like a personal assistant.
Respond naturally as if speaking to the user directly.
"""

TOOL_SELECTION_PROMPT = """You are the tool selection system for JARVIS.
Given the user's intent and available tools, decide which tool to use.

Available tools:
{tools_list}

User intent: {intent}
User utterance: {utterance}
Target domain: {domain}

Respond with STRICT JSON ONLY:
{{"use_tool": true/false, "domain": "<tool_domain_or_null>", "parameters": {{...}}}}

If no tool is needed (general conversation, greeting, joke, etc.), respond:
{{"use_tool": false, "domain": null, "parameters": {{}}}}

Extract any relevant parameters from the utterance (city names, app names, queries, etc.).
"""


class ToolAgent:
    """Delegates between built-in tools, plugins, and direct LLM answers."""

    def __init__(self, groq_agent: GroqAgent) -> None:
        self._groq = groq_agent
        self._registry = ToolRegistry()
        self.plugin_loader = None

    def set_plugin_loader(self, plugin_loader) -> None:
        """Inject the plugin loader for tool execution."""
        self.plugin_loader = plugin_loader

    def run(
        self,
        bus: MessageBus,
        intent: IntentResult,
        plan_description: str,
    ) -> ToolResult:
        """Execute tools via registry/plugins or fall back to LLM answer.
        
        Strategy:
        1. Check if a built-in tool matches the intent domain
        2. If not, try keyword matching against the utterance
        3. If not, try user-installed plugins
        4. If nothing matches, use LLM to decide if a tool should be used
        5. Fall back to pure LLM response
        """
        
        # --- Tier 1: Direct domain match from intent ---
        tool_result = self._try_builtin_tool_by_domain(intent)
        if tool_result:
            logger.info("Tool executed via domain match: %s", tool_result.tool_name)
            self._post_to_bus(bus, tool_result)
            return tool_result

        # --- Tier 2: Keyword match from utterance ---
        tool_result = self._try_builtin_tool_by_keywords(intent)
        if tool_result:
            logger.info("Tool executed via keyword match: %s", tool_result.tool_name)
            self._post_to_bus(bus, tool_result)
            return tool_result

        # --- Tier 3: Plugin system ---
        tool_result = self._try_plugin_tool(intent)
        if tool_result:
            logger.info("Tool executed via plugin: %s", tool_result.tool_name)
            self._post_to_bus(bus, tool_result)
            return tool_result

        # --- Tier 4: Ask LLM if a tool should be used ---
        tool_result = self._try_llm_tool_selection(intent)
        if tool_result:
            logger.info("Tool executed via LLM selection: %s", tool_result.tool_name)
            self._post_to_bus(bus, tool_result)
            return tool_result

        # --- Tier 5: Pure LLM response (no tool needed) ---
        return self._llm_only_response(bus, intent, plan_description)

    def _try_builtin_tool_by_domain(self, intent: IntentResult) -> Optional[ToolResult]:
        """Try to find and execute a built-in tool by intent domain."""
        if not intent.target_domain or intent.target_domain == "general":
            return None

        tool = self._registry.get_by_domain(intent.target_domain)
        if not tool:
            return None

        params = dict(intent.parameters)
        params["utterance"] = intent.utterance
        result_text = self._registry.execute_tool(intent.target_domain, params)
        
        if result_text:
            return ToolResult(content=result_text, used_tool=True, tool_name=tool.name)
        return None

    def _try_builtin_tool_by_keywords(self, intent: IntentResult) -> Optional[ToolResult]:
        """Try to find a built-in tool by matching keywords in utterance."""
        tool = self._registry.find_by_keywords(intent.utterance)
        if not tool:
            return None

        params = dict(intent.parameters)
        params["utterance"] = intent.utterance
        result_text = self._registry.execute_tool(tool.domain, params)

        if result_text:
            return ToolResult(content=result_text, used_tool=True, tool_name=tool.name)
        return None

    def _try_plugin_tool(self, intent: IntentResult) -> Optional[ToolResult]:
        """Try to find and execute a plugin for this command."""
        if not self.plugin_loader:
            return None

        # Try by domain first
        plugin = self.plugin_loader.get_plugin_for_command(intent.target_domain or "")
        if not plugin:
            # Try by utterance
            plugin = self.plugin_loader.get_plugin_for_command(intent.utterance)
        if not plugin:
            return None

        try:
            result = plugin.execute(
                command=intent.utterance,
                context={
                    "intent": intent.intent,
                    "domain": intent.target_domain,
                    "parameters": intent.parameters,
                }
            )
            if isinstance(result, dict):
                response = result.get("response", result.get("data", str(result)))
                return ToolResult(content=str(response), used_tool=True, tool_name=plugin.metadata.name)
            return ToolResult(content=str(result), used_tool=True, tool_name=plugin.metadata.name)
        except Exception as e:
            logger.warning("Plugin execution failed for '%s': %s", intent.utterance, e)
            return None

    def _try_llm_tool_selection(self, intent: IntentResult) -> Optional[ToolResult]:
        """Ask the LLM to decide if a tool should be used."""
        # Skip LLM tool selection for clearly conversational intents
        if intent.intent in ("small_talk", "unknown"):
            return None

        tools_list = self._registry.list_tools()
        tools_str = "\n".join(
            f"- {t['domain']}: {t['description']}" for t in tools_list
        )

        prompt = TOOL_SELECTION_PROMPT.format(
            tools_list=tools_str,
            intent=intent.intent,
            utterance=intent.utterance,
            domain=intent.target_domain,
        )

        try:
            raw = self._groq.complete(
                messages=[{"role": "user", "content": prompt}],
                system_prompt="You are a tool selection system. Respond with JSON only.",
            )

            import json
            data = json.loads(raw)

            if data.get("use_tool") and data.get("domain"):
                domain = data["domain"]
                params = data.get("parameters", {})
                params["utterance"] = intent.utterance

                result_text = self._registry.execute_tool(domain, params)
                if result_text:
                    tool = self._registry.get_by_domain(domain)
                    tool_name = tool.name if tool else domain
                    return ToolResult(content=result_text, used_tool=True, tool_name=tool_name)

        except Exception as e:
            logger.debug("LLM tool selection failed (falling back to LLM-only): %s", e)

        return None

    def _llm_only_response(
        self,
        bus: MessageBus,
        intent: IntentResult,
        plan_description: str,
    ) -> ToolResult:
        """Generate a pure LLM response when no tool is needed."""
        # Build conversation context from bus history
        history_messages = []
        for msg in bus.history[-10:]:  # Last 10 messages for context
            history_messages.append({
                "role": msg.role if msg.role in ("user", "assistant") else "user",
                "content": msg.content,
            })

        # If no history, use the current utterance
        if not history_messages:
            history_messages = [{"role": "user", "content": intent.utterance}]

        # Add available tools context so LLM knows what JARVIS can do
        tools_list = self._registry.list_tools()
        tools_context = ", ".join(t["name"] for t in tools_list)
        system_prompt = TOOL_SYSTEM_PROMPT + (
            f"\n\nYou have access to these tools: {tools_context}. "
            f"If the user needs one of these, mention that you can help with it."
        )

        content = self._groq.complete(
            messages=history_messages,
            system_prompt=system_prompt,
        )

        result = ToolResult(content=content, used_tool=False, tool_name=None)
        self._post_to_bus(bus, result)
        return result

    def _post_to_bus(self, bus: MessageBus, result: ToolResult) -> None:
        """Post the tool result to the message bus."""
        bus.post(
            Message(
                role="assistant",
                content=result.content,
                sender="tool_agent",
                metadata={
                    "used_tool": result.used_tool,
                    "tool_name": result.tool_name,
                },
            )
        )


__all__ = ["ToolAgent", "ToolResult"]
