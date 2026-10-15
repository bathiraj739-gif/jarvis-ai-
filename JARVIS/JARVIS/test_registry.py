import os
import sys
import logging
from pathlib import Path

# Setup path
sys.path.insert(0, str(Path(__file__).parent.absolute()))

from brain.tool_registry import ToolRegistry
from brain.intent_agent import IntentResult

logging.basicConfig(level=logging.INFO)

def test_tool_registry():
    registry = ToolRegistry()
    
    print("\n--- Testing Tool Registry ---")
    tools = registry.list_tools()
    print(f"Registered {len(tools)} tools:")
    for t in tools:
        print(f"  - {t['domain']}: {t['name']}")
        
    print("\n--- Testing Keyword Matching ---")
    test_phrases = [
        "what is the weather in london?",
        "search the web for python tutorials",
        "open application notepad",
        "what time is it?",
        "take a screenshot",
        "system status please"
    ]
    
    for phrase in test_phrases:
        tool = registry.find_by_keywords(phrase)
        if tool:
            print(f"'{phrase}' -> Matched: {tool.name} ({tool.domain})")
        else:
            print(f"'{phrase}' -> NO MATCH")

if __name__ == "__main__":
    test_tool_registry()
