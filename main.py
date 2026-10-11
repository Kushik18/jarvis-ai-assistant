"""
JARVIS AI Assistant - Main Application
Entry point for the JARVIS desktop assistant.

Controls:
- Say "Hey Jarvis" to activate (wake word)
- Press 'J' key to activate (works with caps lock on/off)
- Speak your command after activation
- JARVIS will respond with voice and display in GUI
"""

import sys
import os
import threading
import time
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QThread, pyqtSignal
from pynput import keyboard

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import core modules
from gui.main_window import JarvisGUI
from core.ai_brain import AIBrain
from core.auth import Authenticator
from core.voice_engine import VoiceEngine
from core.desktop_actions import DesktopActions
from core.memory_manager import MemoryManager
from core.utilities import (
    MediaController, VolumeController, ClipboardManager,
    Calculator, ReminderManager, FileSearcher, WindowManager, NewsReader,
    WhatsAppMessenger
)
from core.gmail_reader import GmailReader
from core.extras import (
    CalendarManager, TimerManager, BrightnessController,
    CustomCommandManager, BatteryMonitor
)


class WakeWordListener(QThread):
    """Background thread that listens for 'Hey Jarvis' wake word.
    OPTIMIZED: Only sends API requests when speech is detected, with delays to save quota.
    """
    
    wake_word_detected = pyqtSignal()
    command_detected = pyqtSignal(str)  # NEW: Emit command directly
    
    def __init__(self, voice_engine):
        super().__init__()
        self.voice_engine = voice_engine
        self.is_running = True
        self.is_paused = False
        self.wake_phrases = ["hey jarvis", "hey jarwis", "hey javis", "a jarvis", "hey travis", "jarvis"]
    
    def run(self):
        """Continuously listen for wake word with optimized API usage."""
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        
        # Higher threshold = only triggers on clear speech, not background noise
        recognizer.energy_threshold = 4000
        recognizer.dynamic_energy_threshold = False  # Fixed threshold saves API calls
        recognizer.pause_threshold = 0.8
        
        print("[Wake Word Listener] Started - Say 'Hey Jarvis' or press 'J'")
        
        while self.is_running:
            if self.is_paused:
                time.sleep(0.5)
                continue
            
            try:
                with sr.Microphone() as source:
                    # Wait for speech with longer timeout
                    try:
                        audio = recognizer.listen(source, timeout=3, phrase_time_limit=4)
                    except sr.WaitTimeoutError:
                        # No speech detected, wait a bit before trying again
                        time.sleep(0.5)
                        continue
                    
                    # Only make API call if we captured audio
                    try:
                        text = recognizer.recognize_google(audio).lower()
                        print(f"[Wake Word Listener] Heard: {text}")
                        
                        # Check if any wake phrase is in the text
                        wake_word_found = False
                        for phrase in self.wake_phrases:
                            if phrase in text:
                                wake_word_found = True
                                # Extract command after wake word (if any)
                                command_text = text.split(phrase, 1)[-1].strip()
                                
                                if command_text:
                                    print(f"[Wake Word Listener] Command: {command_text}")
                                    self.command_detected.emit(command_text)
                                else:
                                    print("[Wake Word Listener] Wake word detected, waiting for command...")
                                    self.wake_word_detected.emit()
                                
                                time.sleep(1)  # Pause after activation
                                break
                        
                    except sr.UnknownValueError:
                        pass  # Didn't understand, just continue
                    except sr.RequestError as e:
                        print(f"[Wake Word Listener] API error, pausing 5s: {e}")
                        time.sleep(5)  # Longer wait on API error
                    
                    # Brief pause between successful listens to reduce API calls
                    time.sleep(0.3)
                        
            except Exception as e:
                # Microphone error, wait before retry
                time.sleep(1)
    
    def pause(self):
        """Pause wake word listening."""
        self.is_paused = True
    
    def resume(self):
        """Resume wake word listening."""
        self.is_paused = False
    
    def stop(self):
        """Stop the listener."""
        self.is_running = False


class JarvisController(QThread):
    """Main controller thread for JARVIS operations."""
    
    log_signal = pyqtSignal(str)
    status_signal = pyqtSignal(str, str)
    listening_signal = pyqtSignal(bool)
    auth_signal = pyqtSignal(bool)
    
    def __init__(self):
        super().__init__()
        
        # Initialize components
        print("Initializing JARVIS components...")
        
        # Core components
        self.ai_brain = AIBrain()
        self.authenticator = Authenticator()
        self.voice_engine = VoiceEngine()
        self.desktop_actions = DesktopActions()
        self.memory_manager = MemoryManager()
        
        # New utilities
        self.media_controller = MediaController()
        self.volume_controller = VolumeController()
        self.clipboard_manager = ClipboardManager()
        self.calculator = Calculator()
        self.reminder_manager = ReminderManager()
        self.file_searcher = FileSearcher()
        self.window_manager = WindowManager()
        self.news_reader = NewsReader()
        self.whatsapp_messenger = WhatsAppMessenger()
        self.gmail_reader = GmailReader()
        
        # Extra features
        self.calendar_manager = CalendarManager()
        self.timer_manager = TimerManager()
        self.brightness_controller = BrightnessController()
        self.custom_commands = CustomCommandManager()
        self.battery_monitor = BatteryMonitor()
        
        self.user_name = self.memory_manager.get_user_name()
        self.is_running = True
        self.is_listening = False
        self.activation_key = self.voice_engine.get_activation_key()
        
        # Setup keyboard listener
        self.keyboard_listener = None
        
        # Setup wake word listener
        self.wake_word_listener = None
        
        print("JARVIS components initialized.")
    
    def run(self):
        """Main run loop."""
        # Welcome message
        self.log_signal.emit(f"JARVIS: Good day, {self.user_name}. I am at your service.")
        self.log_signal.emit(f"JARVIS: Say 'Hey Jarvis' or press '{self.activation_key.upper()}' to activate.")
        
        # Bypass authentication if no webcam/models
        self.authenticator.bypass_authentication()
        self.auth_signal.emit(True)
        
        # Speak welcome
        self.voice_engine.speak(f"Good day, {self.user_name}. I am at your service. Say Hey Jarvis or press J to activate.", 
                                self.log_signal.emit)
        
        # Start keyboard listener
        self.start_keyboard_listener()
        
        # Start wake word listener
        self.start_wake_word_listener()
        
        # Keep thread alive
        while self.is_running:
            self.msleep(100)
    
    def start_keyboard_listener(self):
        """Start the keyboard listener for activation key (case-insensitive)."""
        def on_press(key):
            try:
                # Handle both regular char and special keys
                if hasattr(key, 'char') and key.char:
                    # Check if the key is 'j' or 'J' (case insensitive)
                    if key.char.lower() == self.activation_key.lower():
                        if not self.is_listening:
                            self.activate_listening()
            except Exception as e:
                print(f"Key press error: {e}")
        
        self.keyboard_listener = keyboard.Listener(on_press=on_press)
        self.keyboard_listener.start()
    
    def start_wake_word_listener(self):
        """Start the wake word listener."""
        self.wake_word_listener = WakeWordListener(self.voice_engine)
        self.wake_word_listener.wake_word_detected.connect(self.activate_listening)
        self.wake_word_listener.command_detected.connect(self.process_direct_command)
        self.wake_word_listener.start()
    
    def process_direct_command(self, command):
        """Process a command detected directly with wake word."""
        if self.is_listening:
            return
        
        self.is_listening = True
        self.listening_signal.emit(True)
        self.status_signal.emit("PROCESSING", "#50C878")
        self.log_signal.emit(f"Command: {command}")
        
        # Pause wake word listener while processing
        if self.wake_word_listener:
            self.wake_word_listener.pause()
        
        # Process the command in a thread
        def process():
            try:
                self.process_command(command)
            finally:
                self._reset_listening()
        
        threading.Thread(target=process, daemon=True).start()
    
    def activate_listening(self):
        """Activate voice listening mode."""
        if self.is_listening:
            return
        
        self.is_listening = True
        self.listening_signal.emit(True)
        self.status_signal.emit("LISTENING", "#50C878")
        self.log_signal.emit("Activated - listening for your command...")
        
        # Pause wake word listener while processing command
        if self.wake_word_listener:
            self.wake_word_listener.pause()
        
        # Play activation sound/beep
        self.voice_engine.speak("Yes?", None)
        
        # Listen for command in a separate thread to not block
        threading.Thread(target=self._listen_and_process, daemon=True).start()
    
    def _listen_and_process(self):
        """Listen for command and process it."""
        try:
            command, audio_path = self.voice_engine.listen_for_command(self.log_signal.emit)
            
            if command:
                # Optional voice verification
                if self.authenticator.is_voice_auth_available():
                    if not self.authenticator.verify_voice(audio_path):
                        self.voice_engine.speak("Voice not recognized.", self.log_signal.emit)
                        self._reset_listening()
                        return
                
                # Clean up temp audio
                if audio_path and os.path.exists(audio_path):
                    os.remove(audio_path)
                
                # Process the command
                self.process_command(command)
            else:
                self.log_signal.emit("No command detected.")
            
        except Exception as e:
            self.log_signal.emit(f"Error: {e}")
            print(f"Listen error: {e}")
        
        finally:
            self._reset_listening()
    
    def _reset_listening(self):
        """Reset listening state."""
        self.is_listening = False
        self.listening_signal.emit(False)
        self.status_signal.emit("READY", "#E6BE8A")
        
        # Resume wake word listener
        if self.wake_word_listener:
            self.wake_word_listener.resume()
    
    def process_command(self, command):
        """Process user command with enhanced capabilities."""
        command_lower = command.lower().strip()
        
        self.status_signal.emit("PROCESSING", "#FFD700")
        
        # Check for exit commands
        if command_lower in ["exit", "quit", "goodbye", "bye", "stop"]:
            self.voice_engine.speak(f"Goodbye, {self.user_name}. Have a great day.", self.log_signal.emit)
            self.stop()
            QApplication.quit()
            return
        
        # Check for custom routines
        routine_tasks = self.memory_manager.get_routine(command_lower)
        if routine_tasks:
            self.voice_engine.speak(f"Executing routine: {command}", self.log_signal.emit)
            for task in routine_tasks:
                self.process_command(task)
            return
        
        # System info commands
        if "what time" in command_lower or "current time" in command_lower:
            time_str = self.desktop_actions.get_time()
            response = f"The current time is {time_str}."
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "what date" in command_lower or "today's date" in command_lower or "what day" in command_lower:
            date_str = self.desktop_actions.get_date()
            response = f"Today is {date_str}."
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # ===== NEW: Open folder in VS Code =====
        # Patterns: "open folder X in vs code", "open X folder in vscode", "code open X"
        if ("vs code" in command_lower or "vscode" in command_lower) and ("folder" in command_lower or "open" in command_lower):
            # Extract folder name
            folder = command_lower
            for word in ["open", "folder", "in", "vs code", "vscode", "the", "my"]:
                folder = folder.replace(word, "")
            folder = folder.strip()
            if folder:
                response = self.desktop_actions.open_folder_in_vscode(folder)
                self.voice_engine.speak(response, self.log_signal.emit)
                return
        
        # ===== NEW: Write/Type in application =====
        # Patterns: "write X in word", "type X in notepad", "write in word X"
        if "write" in command_lower or "type" in command_lower:
            # Check for app mentions
            apps = ["word", "notepad", "vs code", "vscode", "excel"]
            target_app = None
            text_to_write = command_lower
            
            for app in apps:
                if app in command_lower:
                    target_app = app
                    break
            
            if target_app:
                # Extract the text to write
                text_to_write = command_lower
                for word in ["write", "type", "in", target_app, "the", "text"]:
                    text_to_write = text_to_write.replace(word, "")
                text_to_write = text_to_write.strip()
                
                if text_to_write:
                    response = self.desktop_actions.write_in_app(target_app, text_to_write)
                    self.voice_engine.speak(response, self.log_signal.emit)
                    return
                else:
                    # Just open the app
                    response = self.desktop_actions.open_application(target_app)
                    self.voice_engine.speak(f"{response} What would you like me to write?", self.log_signal.emit)
                    return
        
        # ===== NEW: Open website =====
        # Patterns: "open youtube", "go to github", "open website google"
        if any(word in command_lower for word in ["go to", "visit", "open website", "open site"]):
            site = command_lower
            for word in ["go to", "visit", "open website", "open site", "open", "the"]:
                site = site.replace(word, "")
            site = site.strip()
            if site:
                response = self.desktop_actions.open_website(site)
                self.voice_engine.speak(response, self.log_signal.emit)
                return
        
        # ===== NEW: YouTube search =====
        if "youtube" in command_lower and ("search" in command_lower or "find" in command_lower or "play" in command_lower):
            query = command_lower
            for word in ["search", "find", "play", "on", "youtube", "for", "video"]:
                query = query.replace(word, "")
            query = query.strip()
            if query:
                response = self.desktop_actions.search_youtube(query)
                self.voice_engine.speak(response, self.log_signal.emit)
                return
        
        # ===== NEW: Open folder in explorer =====
        if "folder" in command_lower and "open" in command_lower:
            folder = command_lower
            for word in ["open", "folder", "the", "my", "in explorer"]:
                folder = folder.replace(word, "")
            folder = folder.strip()
            if folder:
                response = self.desktop_actions.open_folder_in_explorer(folder)
                self.voice_engine.speak(response, self.log_signal.emit)
                return
        
        # Application commands (standard open)
        if command_lower.startswith("open "):
            app_name = command_lower.replace("open ", "").strip()
            # Check if it's a website
            if any(site in app_name for site in ["youtube", "google", "gmail", "github", ".com", ".org", ".in"]):
                response = self.desktop_actions.open_website(app_name)
            else:
                response = self.desktop_actions.open_application(app_name)
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if command_lower.startswith("close "):
            app_name = command_lower.replace("close ", "").strip()
            response = self.desktop_actions.close_application(app_name)
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # Web search (Google)
        if command_lower.startswith("search for ") or command_lower.startswith("google ") or command_lower.startswith("search "):
            query = command_lower.replace("search for ", "").replace("google ", "").replace("search ", "").strip()
            response = self.desktop_actions.search_web(query)
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # Screenshot
        if "screenshot" in command_lower or "screen shot" in command_lower:
            response = self.desktop_actions.take_screenshot()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # System commands
        if any(cmd in command_lower for cmd in ["lock screen", "lock computer", "shutdown", "restart", "sleep"]):
            response = self.desktop_actions.system_command(command_lower)
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # Clear conversation
        if "clear history" in command_lower or "forget everything" in command_lower:
            response = self.ai_brain.clear_history()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # ===== MUSIC CONTROL =====
        if any(word in command_lower for word in ["play music", "pause music", "resume music", "play song", "pause song"]):
            response = self.media_controller.play_pause()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if any(word in command_lower for word in ["next song", "next track", "skip song", "skip track"]):
            response = self.media_controller.next_track()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if any(word in command_lower for word in ["previous song", "previous track", "last song", "go back"]):
            response = self.media_controller.previous_track()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "stop music" in command_lower or "stop playing" in command_lower:
            response = self.media_controller.stop()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "open spotify" in command_lower:
            response = self.media_controller.open_spotify()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # ===== VOLUME CONTROL =====
        if "volume up" in command_lower or "increase volume" in command_lower or "louder" in command_lower:
            response = self.volume_controller.volume_up()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "volume down" in command_lower or "decrease volume" in command_lower or "quieter" in command_lower or "lower volume" in command_lower:
            response = self.volume_controller.volume_down()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if command_lower in ["mute", "unmute"] or "mute" in command_lower:
            response = self.volume_controller.mute()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "set volume to" in command_lower or "volume to" in command_lower:
            # Extract number
            import re
            numbers = re.findall(r'\d+', command_lower)
            if numbers:
                level = int(numbers[0])
                response = self.volume_controller.set_volume(level)
                self.voice_engine.speak(response, self.log_signal.emit)
                return
        
        # ===== CALCULATOR =====
        if any(word in command_lower for word in ["calculate", "what is", "what's", "how much is"]):
            # Check if it's a math question
            if any(op in command_lower for op in ["plus", "minus", "times", "divided", "x", "+", "-", "*", "/", "percent", "squared"]):
                expr = command_lower
                for word in ["calculate", "what is", "what's", "how much is"]:
                    expr = expr.replace(word, "")
                expr = expr.strip()
                response = self.calculator.calculate(expr)
                self.voice_engine.speak(response, self.log_signal.emit)
                return
        
        # ===== REMINDERS =====
        if "remind me" in command_lower or "set reminder" in command_lower or "set a reminder" in command_lower:
            import re
            # Extract time and message
            # Pattern: "remind me in X minutes to ..." or "remind me to ... in X minutes"
            minutes_match = re.search(r'in (\d+) minute', command_lower)
            hours_match = re.search(r'in (\d+) hour', command_lower)
            
            message = command_lower
            for word in ["remind me", "set reminder", "set a reminder", "to", "in", "minutes", "minute", "hours", "hour"]:
                message = re.sub(rf'\b{word}\b', '', message)
            message = re.sub(r'\d+', '', message).strip()
            
            if not message:
                message = "You have a reminder!"
            
            minutes = int(minutes_match.group(1)) if minutes_match else 0
            hours = int(hours_match.group(1)) if hours_match else 0
            
            if minutes > 0 or hours > 0:
                response = self.reminder_manager.add_reminder(message, minutes=minutes, hours=hours)
                self.voice_engine.speak(response, self.log_signal.emit)
                return
        
        # ===== CLIPBOARD =====
        if "copy that" in command_lower or "copy this" in command_lower or "copy selection" in command_lower:
            response = self.clipboard_manager.copy_selection()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "paste" in command_lower or "paste that" in command_lower:
            response = self.clipboard_manager.paste()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "what did i copy" in command_lower or "show clipboard" in command_lower or "what's in clipboard" in command_lower:
            content = self.clipboard_manager.get_clipboard()
            response = f"Clipboard contains: {content[:100]}" if len(content) > 100 else f"Clipboard contains: {content}"
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # ===== NEWS =====
        if "news" in command_lower or "headlines" in command_lower:
            response = self.news_reader.read_headlines(3)
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # ===== FILE SEARCH =====
        if "find file" in command_lower or "search file" in command_lower or "find files" in command_lower:
            query = command_lower
            for word in ["find file", "search file", "find files", "named", "called"]:
                query = query.replace(word, "")
            query = query.strip()
            
            if query:
                results = self.file_searcher.search(query, max_results=5)
                if results:
                    response = f"Found {len(results)} files. First one is: {os.path.basename(results[0])}"
                    self.voice_engine.speak(response, self.log_signal.emit)
                    # Open the first result
                    self.file_searcher.open_file(results[0])
                else:
                    response = f"No files found matching {query}"
                    self.voice_engine.speak(response, self.log_signal.emit)
                return
        
        # ===== WINDOW MANAGEMENT =====
        if "minimize all" in command_lower or "show desktop" in command_lower:
            response = self.window_manager.minimize_all()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "minimize" in command_lower and "window" in command_lower:
            response = self.window_manager.minimize_current()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "maximize" in command_lower and "window" in command_lower:
            response = self.window_manager.maximize_current()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "close window" in command_lower:
            response = self.window_manager.close_current()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "switch window" in command_lower or "next window" in command_lower or "alt tab" in command_lower:
            response = self.window_manager.switch_window()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "snap left" in command_lower:
            response = self.window_manager.snap_left()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "snap right" in command_lower:
            response = self.window_manager.snap_right()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "task view" in command_lower:
            response = self.window_manager.task_view()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # ===== WHATSAPP =====
        if "open whatsapp" in command_lower:
            response = self.whatsapp_messenger.open_whatsapp_web()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "send whatsapp" in command_lower or "whatsapp message" in command_lower or "message on whatsapp" in command_lower:
            import re
            # Pattern: "send whatsapp to [name/number] saying [message]"
            # or "whatsapp message to [name] [message]"
            
            # Try to extract recipient and message
            text = command_lower
            for word in ["send", "whatsapp", "message", "to", "saying", "that says"]:
                text = text.replace(word, " ")
            text = ' '.join(text.split())  # Clean extra spaces
            
            parts = text.strip()
            if parts:
                # First word is likely the recipient, rest is message
                words = parts.split(' ', 1)
                if len(words) >= 2:
                    recipient = words[0]
                    message = words[1]
                    response = self.whatsapp_messenger.send_message(recipient, message)
                    self.voice_engine.speak(response, self.log_signal.emit)
                    return
                else:
                    self.voice_engine.speak("Please specify who to send to and what message.", self.log_signal.emit)
                    return
        
        if "save whatsapp contact" in command_lower or "add whatsapp contact" in command_lower:
            # Pattern: "save whatsapp contact [name] [number]"
            text = command_lower
            for word in ["save", "add", "whatsapp", "contact"]:
                text = text.replace(word, " ")
            text = ' '.join(text.split())
            
            parts = text.strip().split()
            if len(parts) >= 2:
                name = parts[0]
                number = parts[1]
                response = self.whatsapp_messenger.add_contact(name, number)
                self.voice_engine.speak(response, self.log_signal.emit)
                return
        
        # ===== EMAIL / GMAIL =====
        if any(phrase in command_lower for phrase in ["read my email", "read my emails", "check my email", "check my emails", "any emails", "any new emails"]):
            response = self.gmail_reader.read_emails_summary(count=3, unread_only=True)
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "how many emails" in command_lower or "unread emails" in command_lower:
            count = self.gmail_reader.get_unread_count()
            if count >= 0:
                response = f"You have {count} unread email{'s' if count != 1 else ''}."
            else:
                response = "I couldn't check your emails. Gmail may not be authenticated."
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "authenticate gmail" in command_lower or "setup gmail" in command_lower or "connect gmail" in command_lower:
            if not self.gmail_reader.check_credentials_exist():
                response = self.gmail_reader.get_setup_instructions()
                self.log_signal.emit(response)
                self.voice_engine.speak("I need Gmail API credentials. Check the display for setup instructions.", self.log_signal.emit)
            else:
                response = self.gmail_reader.authenticate()
                self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "gmail setup" in command_lower or "email setup" in command_lower:
            response = self.gmail_reader.get_setup_instructions()
            self.log_signal.emit(response)
            self.voice_engine.speak("I've displayed the Gmail setup instructions.", self.log_signal.emit)
            return
        
        # ===== CALENDAR =====
        if any(phrase in command_lower for phrase in ["my calendar", "my schedule", "my events", "what's on my calendar", "upcoming events"]):
            response = self.calendar_manager.read_events_summary(count=3)
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "authenticate calendar" in command_lower or "connect calendar" in command_lower:
            response = self.calendar_manager.authenticate()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # ===== TIMER =====
        if "set timer" in command_lower or "timer for" in command_lower or "start timer" in command_lower:
            import re
            # Extract minutes
            minutes_match = re.search(r'(\d+)\s*minute', command_lower)
            hours_match = re.search(r'(\d+)\s*hour', command_lower)
            
            total_minutes = 0
            if minutes_match:
                total_minutes += int(minutes_match.group(1))
            if hours_match:
                total_minutes += int(hours_match.group(1)) * 60
            
            if total_minutes > 0:
                def speak_timer(msg):
                    self.voice_engine.speak(msg, self.log_signal.emit)
                
                response = self.timer_manager.set_timer(total_minutes, callback=speak_timer)
                self.voice_engine.speak(response, self.log_signal.emit)
            else:
                self.voice_engine.speak("Please specify how many minutes for the timer.", self.log_signal.emit)
            return
        
        if "cancel timer" in command_lower or "stop timer" in command_lower:
            response = self.timer_manager.cancel_timer()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # ===== BRIGHTNESS =====
        if "brightness up" in command_lower or "increase brightness" in command_lower or "brighter" in command_lower:
            response = self.brightness_controller.brightness_up()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "brightness down" in command_lower or "decrease brightness" in command_lower or "dimmer" in command_lower or "dim screen" in command_lower:
            response = self.brightness_controller.brightness_down()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "set brightness" in command_lower or "brightness to" in command_lower:
            import re
            numbers = re.findall(r'\d+', command_lower)
            if numbers:
                level = int(numbers[0])
                response = self.brightness_controller.set_brightness(level)
                self.voice_engine.speak(response, self.log_signal.emit)
                return
        
        # ===== BATTERY =====
        if any(phrase in command_lower for phrase in ["battery", "battery status", "battery level", "how much battery", "power level"]):
            response = self.battery_monitor.get_battery_status()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        # ===== CUSTOM COMMANDS =====
        if "when i say" in command_lower or "create command" in command_lower:
            # Pattern: "when i say X do Y" or "create command X to do Y"
            import re
            match = re.search(r'when i say ["\']?(.+?)["\']?\s+(?:do|execute|run)\s+(.+)', command_lower)
            if match:
                trigger = match.group(1).strip()
                action = match.group(2).strip()
                response = self.custom_commands.add_command(trigger, action)
                self.voice_engine.speak(response, self.log_signal.emit)
                return
        
        if "list custom commands" in command_lower or "my custom commands" in command_lower or "show commands" in command_lower:
            response = self.custom_commands.list_commands()
            self.voice_engine.speak(response, self.log_signal.emit)
            return
        
        if "delete command" in command_lower or "remove command" in command_lower:
            trigger = command_lower.replace("delete command", "").replace("remove command", "").strip()
            if trigger:
                response = self.custom_commands.remove_command(trigger)
                self.voice_engine.speak(response, self.log_signal.emit)
                return
        
        # Check for custom command triggers
        custom_action = self.custom_commands.check_trigger(command_lower)
        if custom_action:
            self.voice_engine.speak(f"Executing custom command.", self.log_signal.emit)
            self.process_command(custom_action)  # Execute the saved action
            return
        
        # If no specific command matched, send to AI brain
        response = self.ai_brain.get_response(command)
        self.voice_engine.speak(response, self.log_signal.emit)
    
    def stop(self):
        """Stop the controller."""
        self.is_running = False
        if self.keyboard_listener:
            self.keyboard_listener.stop()
        if self.wake_word_listener:
            self.wake_word_listener.stop()
        self.voice_engine.cleanup()
        print("JARVIS controller stopped.")


def main():
    """Main entry point."""
    print("=" * 50)
    print("  J.A.R.V.I.S AI Assistant")
    print("  Just A Rather Very Intelligent System")
    print("=" * 50)
    
    # Create application
    app = QApplication(sys.argv)
    app.setApplicationName("JARVIS AI")
    
    # Create and show GUI
    gui = JarvisGUI()
    gui.show()
    
    # Create controller
    controller = JarvisController()
    
    # Connect signals
    controller.log_signal.connect(gui.update_log)
    controller.status_signal.connect(gui.update_status)
    controller.listening_signal.connect(gui.set_listening)
    controller.auth_signal.connect(gui.set_authorized)
    
    # Start controller
    controller.start()
    
    # Handle application exit
    def on_exit():
        controller.stop()
        controller.wait(1000)
    
    app.aboutToQuit.connect(on_exit)
    
    # Run application
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
