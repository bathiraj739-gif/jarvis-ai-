"""
JARVIS LLM Pipeline Startup Verification.
Validates environment configuration, available models, and connectivity.
"""

from __future__ import annotations

import logging
import os
from typing import Dict, Any, List

logger = logging.getLogger("JARVIS.Startup")


def run_llm_startup_check() -> Dict[str, Any]:
    """
    Run diagnostic verification of all LLM providers and environment.
    Prints status to terminal safely (never printing key values).
    """
    from config import (
        GROQ_API_KEY,
        GROQ_MODEL,
        GROQ_INTENT_MODEL,
        DEEPSEEK_API_KEY,
        DEEPSEEK_MODEL,
        ELEVENLABS_API_KEY,
    )
    from brain.ollama_agent import is_ollama_available

    print("\n" + "=" * 65)
    print("      JARVIS LLM PIPELINE STARTUP VERIFICATION")
    print("=" * 65)

    # 1. API Keys presence
    print("  [API KEYS]")
    print(f"    • GROQ_API_KEY:       {'Loaded' if GROQ_API_KEY else 'NOT CONFIGURED'}")
    print(f"    • DEEPSEEK_API_KEY:   {'Loaded' if DEEPSEEK_API_KEY else 'NOT CONFIGURED (Will skip fallback)'}")
    print(f"    • ELEVENLABS_API_KEY: {'Loaded' if ELEVENLABS_API_KEY else 'NOT CONFIGURED'}")

    # 2. Configured Models
    print("\n  [CONFIGURED MODELS]")
    print(f"    • Chat Model (GROQ_MODEL):         {GROQ_MODEL}")
    print(f"    • Intent Model (GROQ_INTENT_MODEL): {GROQ_INTENT_MODEL}")
    if DEEPSEEK_API_KEY:
        print(f"    • DeepSeek Model (DEEPSEEK_MODEL): {DEEPSEEK_MODEL}")

    # 3. Groq Models List Verification
    groq_models_verified = False
    groq_avail_models: List[str] = []
    if GROQ_API_KEY:
        try:
            from groq import Groq
            client = Groq(api_key=GROQ_API_KEY, timeout=10.0)
            groq_avail_models = [m.id for m in client.models.list().data]
            chat_model_exists = GROQ_MODEL in groq_avail_models
            intent_model_exists = GROQ_INTENT_MODEL in groq_avail_models

            if chat_model_exists and intent_model_exists:
                groq_models_verified = True
                print(f"    [OK] Both '{GROQ_MODEL}' and '{GROQ_INTENT_MODEL}' exist on Groq.")
            else:
                missing = []
                if not chat_model_exists:
                    missing.append(f"Chat model '{GROQ_MODEL}'")
                if not intent_model_exists:
                    missing.append(f"Intent model '{GROQ_INTENT_MODEL}'")
                print(f"\n  [WARNING] {' and '.join(missing)} NOT found in Groq available models!")
                print(f"  [WARNING] Groq Available Models for this key:")
                for m in groq_avail_models:
                    print(f"       - {m}")
                print("  [TIP] Update GROQ_MODEL or GROQ_INTENT_MODEL in your .env file.\n")
        except Exception as exc:
            print(f"    [WARNING] Could not verify models via Groq API: {exc}")
    else:
        print("    [NOTICE] Groq API verification skipped: GROQ_API_KEY missing.")

    # 4. Ollama reachability
    ollama_ok = is_ollama_available(timeout=1.0)
    print("\n  [LOCAL SERVICES]")
    if ollama_ok:
        print("    • Ollama Local Core:  ONLINE (localhost:11434)")
    else:
        print("    • Ollama Local Core:  OFFLINE (skipping quickly, 60s cache)")

    print("=" * 65 + "\n")

    return {
        "groq_configured": bool(GROQ_API_KEY),
        "groq_models_verified": groq_models_verified,
        "deepseek_configured": bool(DEEPSEEK_API_KEY),
        "ollama_available": ollama_ok,
        "available_groq_models": groq_avail_models,
    }


__all__ = ["run_llm_startup_check"]
