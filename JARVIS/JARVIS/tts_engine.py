import threading
import queue
import time
import logging

logger = logging.getLogger("JARVIS.TTS")

class TTSEngine(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True, name="JARVIS-TTS")
        self._q = queue.Queue()
        self.busy = threading.Event()
        self.ready = threading.Event()
        self._engine = None
        self._eleven_ok = False  # ElevenLabs not used; fallback to pyttsx3

    def _init_pyttsx3(self):
        import pyttsx3
        eng = pyttsx3.init()
        eng.setProperty("rate", 165)
        eng.setProperty("volume", 1.0)
        voices = eng.getProperty("voices")
        if voices:
            eng.setProperty("voice", voices[0].id)
        return eng

    def run(self):
        # Initialize strictly pyttsx3
        self._engine = self._init_pyttsx3()
        self.ready.set()
        print("  [BOOT] TTS: pyttsx3 (offline) [OK]", flush=True)

        while True:
            item = self._q.get()
            if item is None:
                break

            text, done_event = item
            self.busy.set()
            try:
                print(f"\n  [JARVIS]: {text}", flush=True)
                self._engine.say(text)
                self._engine.runAndWait()
            except Exception as exc:
                logger.error("[TTS] Speak error: %s", exc)
                # re-init
                try:
                    self._engine = self._init_pyttsx3()
                except:
                    pass
            finally:
                self.busy.clear()
                if done_event:
                    done_event.set()
                self._q.task_done()

    def say(self, text: str) -> None:
        if text:
            self._q.put((text, None))

    def say_sync(self, text: str, timeout: float = 30.0) -> None:
        if text:
            ev = threading.Event()
            self._q.put((text, ev))
            ev.wait(timeout)

    def wait(self, timeout: float = 20.0) -> None:
        deadline = time.time() + timeout
        while (self.busy.is_set() or not self._q.empty()) and time.time() < deadline:
            time.sleep(0.05)

    def stop(self) -> None:
        self._q.put(None)

__all__ = ["TTSEngine"]
