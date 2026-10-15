"""
Voice authentication and speaker verification for JARVIS.

Provides voiceprint verification, owner voice registration,
and speaker identification capabilities.
"""

import json
import os
import logging
import pickle
import hashlib
import time
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import numpy as np
from pathlib import Path

try:
    import speech_recognition as sr
    from scipy.io import wavfile
    from scipy.signal import resample_poly
    from scipy.spatial.distance import cosine
    from sklearn.preprocessing import normalize
    from sklearn.mixture import GaussianMixture
    import librosa
    import sounddevice as sd
    import soundfile as sf
    VOICE_RECOGNITION_AVAILABLE = True
except ImportError:
    VOICE_RECOGNITION_AVAILABLE = False
    logging.warning("Voice recognition libraries not available. Using mock implementation.")


@dataclass
class Voiceprint:
    """Represents a voiceprint for authentication."""
    user_id: str
    username: str
    voice_features: List[float]
    mfcc_features: List[List[float]]
    created_at: datetime
    last_updated: datetime
    confidence_threshold: float
    sample_count: int
    device_info: Dict[str, Any]


@dataclass
class AuthSession:
    """Represents an authentication session."""
    session_id: str
    user_id: str
    voice_features: List[float]
    confidence: float
    created_at: datetime
    expires_at: datetime
    is_authenticated: bool


class VoiceAuthenticator:
    """Voice authentication system for JARVIS."""
    
    def __init__(self, voiceprint_file: str = "security/voiceprint.json"):
        self.voiceprint_file = voiceprint_file
        self.voiceprints: Dict[str, Voiceprint] = {}
        self.current_session: Optional[AuthSession] = None
        self.recognizer = sr.Recognizer() if VOICE_RECOGNITION_AVAILABLE else None
        self.microphone = None
        self.logger = logging.getLogger(__name__)
        
        # Voice authentication parameters
        self.sample_rate = 16000
        self.duration = 5  # seconds
        self.mfcc_count = 13
        self.confidence_threshold = 0.85
        self.min_sample_count = 3
        self.session_timeout = 300  # 5 minutes
        
        # Sensitive commands that require confirmation
        self.sensitive_commands = {
            "delete", "remove", "shutdown", "restart", "format", "erase",
            "purchase", "buy", "sell", "transfer", "send", "payment",
            "admin", "settings", "configure", "modify", "change"
        }
        
        # Guest mode allowed commands
        self.guest_allowed_commands = {
            "time", "weather", "joke", "story", "music", "play", "stop",
            "volume", "what", "who", "where", "when", "how", "help"
        }
        
        self._load_voiceprints()
        self._initialize_microphone()
    
    def _load_voiceprints(self):
        """Load existing voiceprints from file."""
        try:
            if os.path.exists(self.voiceprint_file):
                with open(self.voiceprint_file, 'r') as f:
                    data = json.load(f)
                    for user_id, vp_data in data.items():
                        vp_data['created_at'] = datetime.fromisoformat(vp_data['created_at'])
                        vp_data['last_updated'] = datetime.fromisoformat(vp_data['last_updated'])
                        self.voiceprints[user_id] = Voiceprint(**vp_data)
                self.logger.info(f"Loaded {len(self.voiceprints)} voiceprints")
            else:
                self.logger.info("No existing voiceprints found")
        except Exception as e:
            self.logger.error(f"Error loading voiceprints: {e}")
    
    def _save_voiceprints(self):
        """Save voiceprints to file."""
        try:
            os.makedirs(os.path.dirname(self.voiceprint_file), exist_ok=True)
            data = {}
            for user_id, voiceprint in self.voiceprints.items():
                vp_dict = asdict(voiceprint)
                vp_dict['created_at'] = voiceprint.created_at.isoformat()
                vp_dict['last_updated'] = voiceprint.last_updated.isoformat()
                data[user_id] = vp_dict
            
            with open(self.voiceprint_file, 'w') as f:
                json.dump(data, f, indent=2)
            self.logger.info("Voiceprints saved successfully")
        except Exception as e:
            self.logger.error(f"Error saving voiceprints: {e}")
    
    def _initialize_microphone(self):
        """Initialize microphone for voice recording."""
        if VOICE_RECOGNITION_AVAILABLE:
            try:
                self.microphone = sr.Microphone()
                self.logger.info("Microphone initialized successfully")
            except Exception as e:
                self.logger.error(f"Error initializing microphone: {e}")
                self.microphone = None
        else:
            self.logger.warning("Microphone not available in mock mode")
    
    def _extract_voice_features(self, audio_data: np.ndarray) -> List[float]:
        """Extract voice features from audio data."""
        if not VOICE_RECOGNITION_AVAILABLE:
            # Mock implementation for testing
            return np.random.random(40).tolist()
        
        try:
            # Extract MFCC features
            mfccs = librosa.feature.mfcc(
                y=audio_data,
                sr=self.sample_rate,
                n_mfcc=self.mfcc_count
            )
            
            # Calculate statistical features
            features = []
            for i in range(self.mfcc_count):
                features.extend([
                    np.mean(mfccs[i]),
                    np.std(mfccs[i]),
                    np.max(mfccs[i]),
                    np.min(mfccs[i])
                ])
            
            # Add additional features
            features.extend([
                np.mean(audio_data),
                np.std(audio_data),
                np.max(audio_data),
                np.min(audio_data)
            ])
            
            return features
        except Exception as e:
            self.logger.error(f"Error extracting voice features: {e}")
            return []
    
    def _compare_voiceprints(self, features1: List[float], features2: List[float]) -> float:
        """Compare two voiceprints and return similarity score."""
        if not VOICE_RECOGNITION_AVAILABLE:
            # Mock implementation
            return np.random.random()
        
        try:
            # Convert to numpy arrays
            f1 = np.array(features1)
            f2 = np.array(features2)
            
            # Normalize features
            f1_norm = normalize(f1.reshape(1, -1))[0]
            f2_norm = normalize(f2.reshape(1, -1))[0]
            
            # Calculate cosine similarity
            similarity = 1 - cosine(f1_norm, f2_norm)
            return float(similarity)
        except Exception as e:
            self.logger.error(f"Error comparing voiceprints: {e}")
            return 0.0
    
    def record_audio(self, duration: int = None) -> Optional[np.ndarray]:
        """Record audio from microphone."""
        if duration is None:
            duration = self.duration
        
        if not VOICE_RECOGNITION_AVAILABLE:
            # Mock implementation
            self.logger.info(f"Mock recording {duration} seconds of audio")
            time.sleep(duration)  # Simulate recording
            return np.random.random(int(duration * self.sample_rate))
        
        if not self.microphone:
            self.logger.error("Microphone not available")
            return None
        
        try:
            with self.microphone as source:
                self.logger.info(f"Recording for {duration} seconds...")
                # Adjust for ambient noise
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                
                # Record audio
                audio_data = self.recognizer.listen(source, timeout=duration+5, phrase_time_limit=duration)
                
                # Convert to numpy array
                audio_np = np.frombuffer(audio_data.get_raw_data(), dtype=np.int16)
                audio_float = audio_np.astype(np.float32) / 32768.0
                
                return audio_float
        except Exception as e:
            self.logger.error(f"Error recording audio: {e}")
            return None
    
    def register_voiceprint(self, username: str, user_id: str = None) -> Dict[str, Any]:
        """Register a new voiceprint for the user."""
        try:
            if user_id is None:
                user_id = hashlib.md5(username.encode()).hexdigest()[:8]
            
            self.logger.info(f"Starting voice registration for {username}")
            
            # Collect multiple samples for better accuracy
            all_features = []
            sample_count = 0
            
            while sample_count < self.min_sample_count:
                print(f"\nSample {sample_count + 1}/{self.min_sample_count}")
                print("Please say: 'JARVIS, this is my voice for registration'")
                
                audio_data = self.record_audio()
                if audio_data is not None:
                    features = self._extract_voice_features(audio_data)
                    if features:
                        all_features.append(features)
                        sample_count += 1
                        print("✓ Voice sample captured")
                    else:
                        print("✗ Failed to extract features, please try again")
                else:
                    print("✗ Failed to record audio, please try again")
            
            # Create voiceprint from averaged features
            if all_features:
                avg_features = np.mean(all_features, axis=0).tolist()
                
                voiceprint = Voiceprint(
                    user_id=user_id,
                    username=username,
                    voice_features=avg_features,
                    mfcc_features=all_features,
                    created_at=datetime.now(),
                    last_updated=datetime.now(),
                    confidence_threshold=self.confidence_threshold,
                    sample_count=len(all_features),
                    device_info={
                        "sample_rate": self.sample_rate,
                        "duration": self.duration,
                        "mfcc_count": self.mfcc_count
                    }
                )
                
                self.voiceprints[user_id] = voiceprint
                self._save_voiceprints()
                
                self.logger.info(f"Voiceprint registered for {username} (ID: {user_id})")
                return {
                    "status": "success",
                    "message": f"Voiceprint registered for {username}",
                    "user_id": user_id,
                    "username": username,
                    "sample_count": len(all_features)
                }
            else:
                return {
                    "status": "error",
                    "message": "Failed to collect voice samples"
                }
                
        except Exception as e:
            self.logger.error(f"Error registering voiceprint: {e}")
            return {
                "status": "error",
                "message": f"Registration failed: {str(e)}"
            }
    
    def verify_voice(self, audio_data: np.ndarray = None) -> Dict[str, Any]:
        """Verify voice against registered voiceprints."""
        try:
            if audio_data is None:
                audio_data = self.record_audio()
            
            if audio_data is None:
                return {
                    "status": "error",
                    "message": "No audio data available"
                }
            
            # Extract features from recorded audio
            features = self._extract_voice_features(audio_data)
            if not features:
                return {
                    "status": "error",
                    "message": "Failed to extract voice features"
                }
            
            # Compare against all registered voiceprints
            best_match = None
            best_score = 0.0
            
            for user_id, voiceprint in self.voiceprints.items():
                score = self._compare_voiceprints(features, voiceprint.voice_features)
                if score > best_score:
                    best_score = score
                    best_match = voiceprint
            
            # Create authentication session
            session_id = hashlib.md5(f"{time.time()}{best_score}".encode()).hexdigest()[:16]
            
            is_authenticated = best_score >= self.confidence_threshold if best_match else False
            
            self.current_session = AuthSession(
                session_id=session_id,
                user_id=best_match.user_id if best_match else "guest",
                voice_features=features,
                confidence=best_score,
                created_at=datetime.now(),
                expires_at=datetime.now() + timedelta(seconds=self.session_timeout),
                is_authenticated=is_authenticated
            )
            
            if is_authenticated and best_match:
                self.logger.info(f"Voice authenticated for {best_match.username} (confidence: {best_score:.3f})")
                return {
                    "status": "success",
                    "authenticated": True,
                    "user_id": best_match.user_id,
                    "username": best_match.username,
                    "confidence": best_score,
                    "session_id": session_id,
                    "message": f"Welcome back, {best_match.username}!"
                }
            else:
                self.logger.warning(f"Voice authentication failed (confidence: {best_score:.3f})")
                return {
                    "status": "success",
                    "authenticated": False,
                    "user_id": "guest",
                    "username": "Guest",
                    "confidence": best_score,
                    "session_id": session_id,
                    "message": "Voice not recognized. Guest mode activated."
                }
                
        except Exception as e:
            self.logger.error(f"Error verifying voice: {e}")
            return {
                "status": "error",
                "message": f"Verification failed: {str(e)}"
            }
    
    def is_authenticated(self) -> bool:
        """Check if current session is authenticated."""
        if not self.current_session:
            return False
        
        # Check if session has expired
        if datetime.now() > self.current_session.expires_at:
            self.current_session = None
            return False
        
        return self.current_session.is_authenticated
    
    def get_current_user(self) -> Optional[str]:
        """Get current authenticated user."""
        if self.is_authenticated():
            return self.current_session.user_id
        return None
    
    def requires_voice_confirmation(self, command: str) -> bool:
        """Check if command requires voice confirmation."""
        command_lower = command.lower()
        return any(sensitive_word in command_lower for sensitive_word in self.sensitive_commands)
    
    def is_command_allowed_for_guest(self, command: str) -> bool:
        """Check if command is allowed in guest mode."""
        command_lower = command.lower()
        return any(allowed_word in command_lower for allowed_word in self.guest_allowed_commands)
    
    def request_voice_confirmation(self, action: str) -> Dict[str, Any]:
        """Request voice confirmation for sensitive action."""
        try:
            print(f"\n⚠️  Sensitive action detected: {action}")
            print("Please say: 'JARVIS confirm' to proceed")
            
            # Record confirmation
            audio_data = self.record_audio(duration=3)
            if audio_data is None:
                return {
                    "status": "error",
                    "message": "Failed to record confirmation"
                }
            
            # Simple speech recognition for confirmation
            if VOICE_RECOGNITION_AVAILABLE and self.recognizer:
                try:
                    with sr.AudioFile(audio_data) as source:
                        audio = self.recognizer.record(source)
                    
                    # Try to recognize speech
                    text = self.recognizer.recognize_google(audio).lower()
                    
                    if "confirm" in text and "jarvis" in text:
                        return {
                            "status": "success",
                            "confirmed": True,
                            "message": "Action confirmed"
                        }
                    else:
                        return {
                            "status": "success",
                            "confirmed": False,
                            "message": "Confirmation not detected"
                        }
                except sr.UnknownValueError:
                    return {
                        "status": "error",
                        "confirmed": False,
                        "message": "Could not understand confirmation"
                    }
            else:
                # Mock confirmation
                print("Mock confirmation detected")
                return {
                    "status": "success",
                    "confirmed": True,
                    "message": "Action confirmed (mock)"
                }
                
        except Exception as e:
            self.logger.error(f"Error requesting confirmation: {e}")
            return {
                "status": "error",
                "message": f"Confirmation failed: {str(e)}"
            }
    
    def delete_voiceprint(self, user_id: str) -> Dict[str, Any]:
        """Delete a voiceprint."""
        try:
            if user_id in self.voiceprints:
                username = self.voiceprints[user_id].username
                del self.voiceprints[user_id]
                self._save_voiceprints()
                self.logger.info(f"Voiceprint deleted for {username}")
                return {
                    "status": "success",
                    "message": f"Voiceprint deleted for {username}"
                }
            else:
                return {
                    "status": "error",
                    "message": "Voiceprint not found"
                }
        except Exception as e:
            self.logger.error(f"Error deleting voiceprint: {e}")
            return {
                "status": "error",
                "message": f"Deletion failed: {str(e)}"
            }
    
    def list_voiceprints(self) -> List[Dict[str, Any]]:
        """List all registered voiceprints."""
        voiceprint_list = []
        for user_id, voiceprint in self.voiceprints.items():
            voiceprint_list.append({
                "user_id": user_id,
                "username": voiceprint.username,
                "created_at": voiceprint.created_at.isoformat(),
                "last_updated": voiceprint.last_updated.isoformat(),
                "sample_count": voiceprint.sample_count,
                "confidence_threshold": voiceprint.confidence_threshold
            })
        return voiceprint_list
    
    def update_confidence_threshold(self, user_id: str, threshold: float) -> Dict[str, Any]:
        """Update confidence threshold for a voiceprint."""
        try:
            if user_id in self.voiceprints:
                old_threshold = self.voiceprints[user_id].confidence_threshold
                self.voiceprints[user_id].confidence_threshold = max(0.0, min(1.0, threshold))
                self.voiceprints[user_id].last_updated = datetime.now()
                self._save_voiceprints()
                self.logger.info(f"Updated confidence threshold for {user_id}: {old_threshold} -> {threshold}")
                return {
                    "status": "success",
                    "message": f"Confidence threshold updated: {old_threshold} -> {threshold}"
                }
            else:
                return {
                    "status": "error",
                    "message": "Voiceprint not found"
                }
        except Exception as e:
            self.logger.error(f"Error updating confidence threshold: {e}")
            return {
                "status": "error",
                "message": f"Update failed: {str(e)}"
            }
    
    def get_session_info(self) -> Optional[Dict[str, Any]]:
        """Get current session information."""
        if not self.current_session:
            return None
        
        return {
            "session_id": self.current_session.session_id,
            "user_id": self.current_session.user_id,
            "confidence": self.current_session.confidence,
            "created_at": self.current_session.created_at.isoformat(),
            "expires_at": self.current_session.expires_at.isoformat(),
            "is_authenticated": self.current_session.is_authenticated,
            "time_remaining": (self.current_session.expires_at - datetime.now()).total_seconds()
        }
    
    def cleanup(self):
        """Cleanup resources."""
        try:
            self.current_session = None
            self._save_voiceprints()
            self.logger.info("Voice authenticator cleaned up")
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")

