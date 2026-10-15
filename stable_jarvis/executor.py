import os
import webbrowser
import datetime
import logging

class Executor:
    def __init__(self, audio_system):
        """
        Controls the physical OS actions based on interpreted JSON arrays from Brain.
        Includes safeguards against blocking calls or loop freezes.
        """
        self.audio = audio_system
        
    def execute_steps(self, steps):
        """Loops through and processes steps sequentially without infinite triggers."""
        # Optional safeguard
        if not isinstance(steps, list):
            self.audio.speak("Execution aborted. Intent structure was invalid.")
            return

        # Instant acknowledgment print
        print("[JARVIS]: Understood.")

        for idx, step in enumerate(steps):
            try:
                action = step.get("action")
                args = step.get("args") or {}
                
                # Instant action print
                print(f"[ACTION]: Executing {action}...", flush=True)
                
                if action == "play_youtube":
                    import pywhatkit
                    query = args.get("query", "")
                    # Act first
                    pywhatkit.playonyt(query)
                    # Speak second
                    self.audio.speak(f"Playing {query} on YouTube.")
                    
                elif action == "open_website":
                    url = args.get("url", "")
                    if not url.startswith("http"):
                        url = f"https://{url}"
                    webbrowser.open(url)
                    self.audio.speak(f"Opening {url}.")
                    
                elif action == "open_app":
                    app = args.get("app_name", "").lower()
                    os.system(f"start {app}") # Non-blocking execution
                    self.audio.speak(f"Opening {app}.")
                    
                elif action == "get_time":
                    import datetime
                    t = datetime.datetime.now().strftime("%I:%M %p")
                    self.audio.speak(f"The time is {t}.")
                    
                elif action == "speak":
                    text = args.get("text", "")
                    self.audio.speak(text)
                    
                else:
                    self.audio.speak("I am unable to execute that specific maneuver.")
                    
            except Exception as e:
                print(f"[ERROR EXECUTING STEP] {e}")
                self.audio.speak("A step failed during execution.")
