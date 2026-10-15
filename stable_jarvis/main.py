import os
import sys
from dotenv import load_dotenv

# Import our modular components
from audio_core import AudioSystem
from brain import Brain
from executor import Executor

def setup_environment():
    """Ensure environment is loaded safely and keys are present."""
    load_dotenv()
    groq_api_key = os.environ.get("GROQ_API_KEY")
    if not groq_api_key:
        print("[ERROR] Missing GROQ_API_KEY inside the .env file.")
        print("Please configure .env before starting the system.")
        sys.exit(1)
    return groq_api_key

def main():
    print(r"""
===================================================
      JARVIS STABLE V11 - MULTI-STEP EDITION
===================================================
    """)
    
    # 1. SETUP
    groq_api_key = setup_environment()
    print("Booting core systems...")
    audio    = AudioSystem(groq_api_key=groq_api_key)
    
    # Brain: set use_local_llm=True if you prefer Ollama instead of Groq
    brain    = Brain(api_key=groq_api_key, use_local_llm=False)
    executor = Executor(audio_system=audio)
    print("All systems verified. Ready.")
    
    # 2. CONTROLLED EXECUTION CYCLE
    # Using a finite state loop rather than massive nested whiles.
    while True:
        try:
            print("\n---------------------------------------------------")
            # --- STATE 1: WAKE WORD ---
            audio.wait_for_wake_word(threshold=400)
            
            # --- STATE 2: LISTEN FOR COMMAND ---
            command_text = audio.listen_command(threshold=400)
            if not command_text:
                continue # No text detected, return to wake word state
                
            # Exit command handling directly
            if command_text in ["stop", "exit", "shutdown", "quit"]:
                import winsound
                winsound.Beep(500, 300)
                print("[DONE] System safely terminated by user.")
                break

            # --- STATE 3: PARSE INTENT ---
            print("\nComputing multi-step directive...")
            steps = brain.parse_intent(command_text)
            print(f"[INTENT DETECTED: {len(steps)} Action Step(s)]")
            
            # --- STATE 4: EXECUTE ACTIONS ---
            executor.execute_steps(steps)
            print("[RESPONSE GENERATED]")
            print("[DONE] Execution Cycle Finished Successfully.\n")
            
            # System immediately reverts to Wait_For_Wake state. 
            # No infinite repetition, no double triggering.
            
        except KeyboardInterrupt:
            print("\n[DONE] System safely terminated via KeyboardInterrupt.")
            break
        except Exception as e:
            print(f"\n[CRITICAL ERROR] Execution broken by Exception: {e}")
            import traceback
            traceback.print_exc()
            # Failsafe logic to prevent infinite crashing loop
            import time
            time.sleep(2)

if __name__ == "__main__":
    main()
