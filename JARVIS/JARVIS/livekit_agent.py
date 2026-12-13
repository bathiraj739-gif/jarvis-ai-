"""
JARVIS Autonomous WebRTC Agent (LiveKit System)
-----------------------------------------------
This module provides a fully autonomous, always-on WebRTC connection
using LiveKit. It integrates the JARVIS BrainOrchestrator for intelligent
tool execution, Groq for STT/LLM, and ElevenLabs for TTS.

Features:
- Auto-initialization of core systems
- Zero-latency streaming conversational pipeline
- Comprehensive error handling and failsafes
- Future-ready structure for wake-words and external hardware
"""

import asyncio
import logging
import os
import sys
from typing import Optional

from dotenv import load_dotenv

# Ensure we can import local JARVIS modules safely
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Load Environment Variables BEFORE initializing keys/clients
load_dotenv()

from livekit.agents import (
    AutoSubscribe,
    JobContext,
    WorkerOptions,
    WorkerType,
    cli,
)
from livekit.agents.llm import ChatContext, ToolContext, function_tool
from livekit.agents.voice import Agent
from livekit.plugins import openai, silero, elevenlabs

# Local JARVIS Subsystems
from brain import BrainOrchestrator
from plugins.plugin_loader import get_plugin_loader
from security.security_integration import get_security_manager

# --- Logging Setup ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)
logger = logging.getLogger("JARVIS_LiveKit")

# --- Global State ---
jarvis_brain: Optional[BrainOrchestrator] = None

def validate_environment() -> None:
    required_keys = [
        "LIVEKIT_URL", 
        "LIVEKIT_API_KEY", 
        "LIVEKIT_API_SECRET",
        "GROQ_API_KEY",
        "ELEVENLABS_API_KEY"
    ]
    missing = [key for key in required_keys if not os.environ.get(key)]
    if missing:
        logger.error(f"CRITICAL ERROR: Missing required environment variables: {', '.join(missing)}")
        sys.exit(1)
    logger.info("Environment validation successful.")

def initialize_core_systems() -> None:
    global jarvis_brain
    try:
        logger.info("Initializing JARVIS BrainOrchestrator...")
        jarvis_brain = BrainOrchestrator()
        jarvis_brain.set_plugin_loader(get_plugin_loader())
        jarvis_brain.set_security_manager(get_security_manager())
        logger.info("Core systems initialized successfully.")
    except Exception as e:
        logger.error(f"CRITICAL ERROR: {e}", exc_info=True)
        sys.exit(1)


# Define a custom ToolContext that wraps JARVIS core operations
class JarvisTools(ToolContext):
    def __init__(self):
        super().__init__()

    @function_tool(description="Executes core capabilities of local JARVIS (web search, system control, actions). Call this for EVERY user intent.")
    async def execute_local_jarvis_action(self, command: str) -> str:
        """Proxies the streaming LLM's thought straight into our heavy local Orchestrator."""
        logger.info(f"==> [JARVIS Core Input] '{command}'")
        try:
            # Route to the main logic engine (brain/__init__.py)
            result = jarvis_brain.run_turn(command)
            logger.info(f"<== [JARVIS Core Output] {result.reply[:75]}...")
            return result.reply
        except Exception as e:
            logger.error(f"[JARVIS Brain] Subsystem failure during command '{command}': {e}")
            return "I encountered a critical error while communicating with my central processors. Please try again."


async def entrypoint(ctx: JobContext):
    logger.info(f"New connection authenticated in room: {ctx.room.name}")

    try:
        await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
        logger.info("Established direct audio link to user microphone.")
    except Exception as e:
        logger.error(f"Failed to bind room audio track: {e}")
        return

    system_prompt = (
        "You are JARVIS, a highly autonomous AI voice assistant created to assist the user. "
        "Your personality is modeled after Tony Stark's JARVIS: polite, highly efficient, "
        "witty, and professional. "
        "CRITICAL: To answer ANY question, execute ANY command, check weather, search the web, "
        "or interact with the system, you MUST use the `execute_local_jarvis_action` tool. "
        "Pass the user's exact intent to the tool, and naturally vocalize the returned output."
    )
    
    initial_ctx = ChatContext().append(
        role="system",
        text=system_prompt,
    )

    # Initialize JARVIS tools
    fnc_ctx = JarvisTools()

    try:
        from livekit.agents.voice import AgentSession
        agent = Agent(
            vad=silero.VAD.load(),
            stt=openai.STT(
                base_url="https://api.groq.com/openai/v1",
                api_key=os.environ.get("GROQ_API_KEY"),
                model="whisper-large-v3"
            ),
            llm=openai.LLM(
                base_url="https://api.groq.com/openai/v1",
                api_key=os.environ.get("GROQ_API_KEY"),
                model=os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
            ),
            tts=elevenlabs.TTS(
                api_key=os.environ.get("ELEVENLABS_API_KEY"),
                voice=os.environ.get("ELEVENLABS_VOICE_ID", "Rachel") 
            ),
            instructions=system_prompt,
            chat_ctx=initial_ctx,
            tools=[fnc_ctx],
        )
        session = AgentSession()
    except Exception as e:
        logger.error(f"FATAL: Could not map API pipelines required for streaming agent: {e}")
        return

    session.start(agent, room=ctx.room)

    await asyncio.sleep(1.0) 
    logger.info("Transmitting startup greeting...")
    try:
        await session.say("Hello. JARVIS online. All systems operational. How may I assist you today?", allow_interruptions=True)
    except Exception as e:
        logger.error(f"Failed to play startup greeting: {e}")

def main():
    """Application Server Bootstrapper"""
    print("=================================================================")
    print("        JARVIS AUTONOMOUS AGENT (LIVEKIT WEBRTC PIPELINE)        ")
    print("=================================================================")
    
    # Pre-Flight Checks
    validate_environment()
    initialize_core_systems()
    
    # Start LiveKit Room Loop (keeps process up permanently until manual OS kill)
    logger.info("Engaging primary network daemon...")
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            worker_type=WorkerType.ROOM,
        )
    )


if __name__ == "__main__":
    main()
