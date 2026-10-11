"""
JARVIS Voice Engine
Handles speech recognition (STT) and text-to-speech (TTS).
Uses keyboard activation instead of wake word.
"""

import os
import speech_recognition as sr
import pyttsx3
import threading
from configparser import ConfigParser


class VoiceEngine:
    def __init__(self, config_path='config.ini'):
        config = ConfigParser()
        config.read(config_path)
        
        # Get activation key from config
        self.activation_key = config.get('ACTIVATION', 'ACTIVATION_KEY', fallback='j')
        
        # Speech-to-Text Engine
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 4000
        self.recognizer.dynamic_energy_threshold = True
        
        # Flag for TTS state
        self.is_speaking = False
        
        # TTS lock for thread safety
        self._tts_lock = threading.Lock()
    
    def _create_tts_engine(self):
        """Create a fresh TTS engine instance."""
        engine = pyttsx3.init()
        voices = engine.getProperty('voices')
        
        # Try to find a male voice (usually index 0 on Windows)
        if voices:
            engine.setProperty('voice', voices[0].id)
        
        engine.setProperty('rate', 175)  # Speech rate
        engine.setProperty('volume', 1.0)  # Volume (0.0 to 1.0)
        return engine
    
    def speak(self, text, callback=None):
        """Convert text to speech."""
        if callback:
            try:
                callback(f"JARVIS: {text}")
            except:
                pass
        
        # Use lock to prevent concurrent TTS calls
        with self._tts_lock:
            self.is_speaking = True
            try:
                # Initialize COM for this thread (Windows requirement)
                try:
                    import pythoncom
                    pythoncom.CoInitialize()
                except:
                    pass
                
                # Create fresh engine for each call (fixes threading issues)
                engine = self._create_tts_engine()
                engine.say(text)
                engine.runAndWait()
                engine.stop()
            except Exception as e:
                print(f"TTS Error: {e}")
            finally:
                self.is_speaking = False
    
    def speak_async(self, text, callback=None):
        """Speak in a separate thread to not block."""
        thread = threading.Thread(target=self.speak, args=(text, callback), daemon=True)
        thread.start()
        return thread
    
    def listen_for_command(self, callback=None, timeout=5, phrase_limit=10):
        """Listen for a voice command after activation."""
        with sr.Microphone() as source:
            self.recognizer.pause_threshold = 1.0
            
            if callback:
                try:
                    callback("Listening...")
                except:
                    pass
            
            try:
                # Adjust for ambient noise briefly
                self.recognizer.adjust_for_ambient_noise(source, duration=0.3)
                
                # Listen for audio
                audio = self.recognizer.listen(
                    source, 
                    timeout=timeout, 
                    phrase_time_limit=phrase_limit
                )
                
                # Save audio for potential voice verification
                temp_audio_path = "temp_command.wav"
                with open(temp_audio_path, "wb") as f:
                    f.write(audio.get_wav_data())
                
                # Transcribe using Google Speech Recognition
                command = self.recognizer.recognize_google(audio).lower()
                
                if callback:
                    try:
                        callback(f"You: {command}")
                    except:
                        pass
                
                return command, temp_audio_path
            
            except sr.WaitTimeoutError:
                if callback:
                    try:
                        callback("No speech detected.")
                    except:
                        pass
                return None, None
            
            except sr.UnknownValueError:
                if callback:
                    try:
                        callback("Could not understand audio.")
                    except:
                        pass
                return None, None
            
            except sr.RequestError as e:
                if callback:
                    try:
                        callback(f"Speech service error: {e}")
                    except:
                        pass
                return None, None
            
            except Exception as e:
                print(f"Listen error: {e}")
                return None, None
    
    def get_activation_key(self):
        """Return the activation key."""
        return self.activation_key
    
    def cleanup(self):
        """Clean up resources."""
        pass  # No persistent engine to clean up now


# Test if run directly
if __name__ == "__main__":
    engine = VoiceEngine()
    print(f"Activation key: {engine.get_activation_key()}")
    engine.speak("Hello, I am JARVIS. Voice engine test successful.")
    print("Test complete.")
