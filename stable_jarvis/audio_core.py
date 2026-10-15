import sounddevice as sd
import numpy as np
import pyttsx3
import io, wave

def to_wav_bytes(pcm_data, sample_rate=16000):
    """Converts raw audio numpy array to WAV bytes."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_data.astype(np.int16).tobytes())
    return buf.getvalue()

class AudioSystem:
    def __init__(self):
        # Using local Faster-Whisper for offline STT
        from faster_whisper import WhisperModel
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        compute_type = "float16" if device == "cuda" else "int8"
        self.whisper = WhisperModel("base.en", device=device, compute_type=compute_type)
        
        # Pyttsx3 for reliable offline text-to-speech
        self.tts = pyttsx3.init()
        self.tts.setProperty("rate", 165)
        self.sr_rate = 16000
        
    def speak(self, text):
        print(f"[SPEAKING] {text}")
        self.tts.say(text)
        self.tts.runAndWait()
        
    def wait_for_wake_word(self, threshold=400):
        """Block until the wake word is detected."""
        print("[IDLE] Waiting for 'Jarvis'...")
        chunk = int(self.sr_rate * 0.1) # 100ms steps
        
        with sd.InputStream(samplerate=self.sr_rate, channels=1, dtype='int16') as stream:
            while True:
                data, _ = stream.read(chunk)
                amp = np.abs(data).max()
                
                # Gate triggered
                if amp > threshold:
                    frames = [data.copy()]
                    # Capture 1.5 seconds of audio for wake word check
                    for _ in range(14):
                        d, _ = stream.read(chunk)
                        frames.append(d.copy())
                        
                    wav = to_wav_bytes(np.concatenate(frames), self.sr_rate)
                    
                    try:
                        file_like = io.BytesIO(wav)
                        segments, _ = self.whisper.transcribe(file_like)
                        text = " ".join([s.text for s in segments]).strip().lower()
                        # Allow variations of Jarvis
                        if any(w in text for w in ["jarvis", "javas", "travis", "service"]):
                            print("[WAKE WORD DETECTED]")
                            import winsound
                            winsound.Beep(1000, 300) # Ready beep
                            return
                    except Exception:
                        pass
        
    def listen_command(self, threshold=400):
        """Listen ONCE for a specific command."""
        print("[LISTENING]")
        import winsound
        winsound.Beep(1500, 200) # Start recording beep
        
        chunk = int(self.sr_rate * 0.1)
        frames = []
        silence = 0
        min_chunks = 20  # Minimum 2 seconds
        max_chunks = 100 # Maximum 10 seconds timeout
        
        with sd.InputStream(samplerate=self.sr_rate, channels=1, dtype='int16') as stream:
            for i in range(max_chunks):
                data, _ = stream.read(chunk)
                amp = np.abs(data).max()
                frames.append(data.copy())
                
                # Check for 1 second of continuous silence to stop recording
                if amp > threshold:
                    silence = 0
                else:
                    silence += 1
                    
                if silence > 10 and len(frames) >= min_chunks:
                    break
                    
        winsound.Beep(800, 200) # Stop recording beep
        wav = to_wav_bytes(np.concatenate(frames), self.sr_rate)
        
        try:
            file_like = io.BytesIO(wav)
            segments, _ = self.whisper.transcribe(file_like)
            text = " ".join([s.text for s in segments]).strip().lower()
            print(f"[TEXT RECEIVED: {text}]")
            return text
        except Exception as e:
            print(f"[ERROR STT] {e}")
            return ""
