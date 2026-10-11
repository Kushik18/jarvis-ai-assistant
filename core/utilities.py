"""
JARVIS Utilities - Advanced Features
Music control, volume, clipboard, calculator, reminders, file search, window management.
"""

import os
import re
import time
import json
import threading
import subprocess
from datetime import datetime, timedelta
from ctypes import cast, POINTER
import pyautogui
import pyperclip

# For volume control on Windows
try:
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    VOLUME_AVAILABLE = True
except ImportError:
    VOLUME_AVAILABLE = False
    print("Note: pycaw not installed. Volume control disabled.")


class MediaController:
    """Controls media playback (Spotify, YouTube, etc.)"""
    
    def play_pause(self):
        """Toggle play/pause for current media."""
        pyautogui.press('playpause')
        return "Toggled play/pause."
    
    def next_track(self):
        """Skip to next track."""
        pyautogui.press('nexttrack')
        return "Playing next track."
    
    def previous_track(self):
        """Go to previous track."""
        pyautogui.press('prevtrack')
        return "Playing previous track."
    
    def stop(self):
        """Stop media playback."""
        pyautogui.press('stop')
        return "Stopped playback."
    
    def open_spotify(self):
        """Open Spotify."""
        try:
            subprocess.Popen(["spotify"], shell=True)
            return "Opening Spotify."
        except:
            try:
                os.startfile("spotify")
                return "Opening Spotify."
            except:
                return "Could not open Spotify. Is it installed?"


class VolumeController:
    """Controls system volume."""
    
    def __init__(self):
        self.volume_interface = None
        if VOLUME_AVAILABLE:
            try:
                devices = AudioUtilities.GetSpeakers()
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                self.volume_interface = cast(interface, POINTER(IAudioEndpointVolume))
            except:
                pass
    
    def get_volume(self):
        """Get current volume level (0-100)."""
        if self.volume_interface:
            return int(self.volume_interface.GetMasterVolumeLevelScalar() * 100)
        return -1
    
    def set_volume(self, level):
        """Set volume level (0-100)."""
        if self.volume_interface:
            level = max(0, min(100, level))
            self.volume_interface.SetMasterVolumeLevelScalar(level / 100, None)
            return f"Volume set to {level}%."
        return "Volume control not available."
    
    def volume_up(self, amount=10):
        """Increase volume."""
        if self.volume_interface:
            current = self.get_volume()
            new_level = min(100, current + amount)
            return self.set_volume(new_level)
        # Fallback using keyboard
        for _ in range(amount // 2):
            pyautogui.press('volumeup')
        return f"Volume increased."
    
    def volume_down(self, amount=10):
        """Decrease volume."""
        if self.volume_interface:
            current = self.get_volume()
            new_level = max(0, current - amount)
            return self.set_volume(new_level)
        # Fallback using keyboard
        for _ in range(amount // 2):
            pyautogui.press('volumedown')
        return f"Volume decreased."
    
    def mute(self):
        """Mute/unmute audio."""
        if self.volume_interface:
            is_muted = self.volume_interface.GetMute()
            self.volume_interface.SetMute(not is_muted, None)
            return "Unmuted." if is_muted else "Muted."
        pyautogui.press('volumemute')
        return "Toggled mute."


class ClipboardManager:
    """Manages clipboard operations."""
    
    def __init__(self):
        self.history = []
        self.max_history = 10
    
    def copy_text(self, text):
        """Copy text to clipboard."""
        pyperclip.copy(text)
        self.history.append(text)
        if len(self.history) > self.max_history:
            self.history.pop(0)
        return f"Copied: {text[:30]}..." if len(text) > 30 else f"Copied: {text}"
    
    def paste(self):
        """Paste from clipboard."""
        pyautogui.hotkey('ctrl', 'v')
        return "Pasted from clipboard."
    
    def get_clipboard(self):
        """Get current clipboard content."""
        text = pyperclip.paste()
        return text if text else "Clipboard is empty."
    
    def get_history(self):
        """Get clipboard history."""
        return self.history.copy()
    
    def copy_selection(self):
        """Copy currently selected text."""
        pyautogui.hotkey('ctrl', 'c')
        time.sleep(0.1)
        return "Copied selection."


class Calculator:
    """Performs mathematical calculations."""
    
    def calculate(self, expression):
        """Evaluate a mathematical expression safely."""
        try:
            # Clean the expression
            expr = expression.lower()
            expr = expr.replace('x', '*').replace('×', '*')
            expr = expr.replace('÷', '/').replace('plus', '+')
            expr = expr.replace('minus', '-').replace('times', '*')
            expr = expr.replace('divided by', '/').replace('divide by', '/')
            expr = expr.replace('power', '**').replace('to the power of', '**')
            expr = expr.replace('squared', '**2').replace('cubed', '**3')
            expr = expr.replace('percent of', '*0.01*')
            expr = expr.replace('percent', '*0.01')
            
            # Remove non-math characters
            expr = re.sub(r'[^0-9+\-*/().%\s]', '', expr)
            expr = expr.strip()
            
            if not expr:
                return "I couldn't understand the math expression."
            
            # Safe evaluation
            result = eval(expr, {"__builtins__": {}}, {})
            
            # Format result
            if isinstance(result, float):
                if result == int(result):
                    result = int(result)
                else:
                    result = round(result, 4)
            
            return f"The answer is {result}"
        except Exception as e:
            return f"I couldn't calculate that. Error: {e}"


class ReminderManager:
    """Manages reminders and alarms."""
    
    def __init__(self, reminders_file='memory/reminders.json'):
        self.reminders_file = reminders_file
        self.reminders = []
        self.load_reminders()
        self.reminder_thread = None
        self.running = False
    
    def load_reminders(self):
        """Load reminders from file."""
        try:
            if os.path.exists(self.reminders_file):
                with open(self.reminders_file, 'r') as f:
                    self.reminders = json.load(f)
        except:
            self.reminders = []
    
    def save_reminders(self):
        """Save reminders to file."""
        try:
            os.makedirs(os.path.dirname(self.reminders_file), exist_ok=True)
            with open(self.reminders_file, 'w') as f:
                json.dump(self.reminders, f, indent=2)
        except Exception as e:
            print(f"Error saving reminders: {e}")
    
    def add_reminder(self, message, minutes=0, hours=0, at_time=None):
        """Add a new reminder."""
        if at_time:
            # Parse time like "7:00 AM" or "19:30"
            try:
                reminder_time = datetime.strptime(at_time, "%I:%M %p")
                now = datetime.now()
                reminder_time = reminder_time.replace(year=now.year, month=now.month, day=now.day)
                if reminder_time < now:
                    reminder_time += timedelta(days=1)
            except:
                try:
                    reminder_time = datetime.strptime(at_time, "%H:%M")
                    now = datetime.now()
                    reminder_time = reminder_time.replace(year=now.year, month=now.month, day=now.day)
                    if reminder_time < now:
                        reminder_time += timedelta(days=1)
                except:
                    return "I couldn't understand the time format."
        else:
            reminder_time = datetime.now() + timedelta(minutes=minutes, hours=hours)
        
        reminder = {
            "message": message,
            "time": reminder_time.isoformat(),
            "created": datetime.now().isoformat(),
            "triggered": False
        }
        self.reminders.append(reminder)
        self.save_reminders()
        
        time_str = reminder_time.strftime("%I:%M %p")
        return f"Reminder set for {time_str}: {message}"
    
    def get_pending_reminders(self):
        """Get all pending reminders."""
        pending = []
        for r in self.reminders:
            if not r.get("triggered", False):
                pending.append(r)
        return pending
    
    def check_reminders(self, speak_callback=None):
        """Check for due reminders."""
        now = datetime.now()
        triggered = []
        
        for reminder in self.reminders:
            if reminder.get("triggered"):
                continue
            
            reminder_time = datetime.fromisoformat(reminder["time"])
            if now >= reminder_time:
                reminder["triggered"] = True
                triggered.append(reminder["message"])
                if speak_callback:
                    speak_callback(f"Reminder: {reminder['message']}")
        
        if triggered:
            self.save_reminders()
        
        return triggered
    
    def start_checker(self, speak_callback=None):
        """Start background reminder checker."""
        self.running = True
        def checker():
            while self.running:
                self.check_reminders(speak_callback)
                time.sleep(30)  # Check every 30 seconds
        
        self.reminder_thread = threading.Thread(target=checker, daemon=True)
        self.reminder_thread.start()
    
    def stop_checker(self):
        """Stop the reminder checker."""
        self.running = False


class FileSearcher:
    """Searches for files on the system."""
    
    def __init__(self):
        self.common_locations = [
            os.path.expanduser("~\\Desktop"),
            os.path.expanduser("~\\Documents"),
            os.path.expanduser("~\\Downloads"),
            os.path.expanduser("~\\Pictures"),
            "D:\\Jarvis",
        ]
    
    def search(self, query, max_results=10):
        """Search for files matching query."""
        results = []
        query_lower = query.lower()
        
        for location in self.common_locations:
            if not os.path.exists(location):
                continue
            
            try:
                for root, dirs, files in os.walk(location):
                    # Skip hidden and system directories
                    dirs[:] = [d for d in dirs if not d.startswith('.')]
                    
                    for file in files:
                        if query_lower in file.lower():
                            full_path = os.path.join(root, file)
                            results.append(full_path)
                            if len(results) >= max_results:
                                return results
            except PermissionError:
                continue
        
        return results
    
    def open_file(self, filepath):
        """Open a file with default application."""
        if os.path.exists(filepath):
            os.startfile(filepath)
            return f"Opening {os.path.basename(filepath)}"
        return f"File not found: {filepath}"


class WindowManager:
    """Manages application windows."""
    
    def minimize_all(self):
        """Minimize all windows (show desktop)."""
        pyautogui.hotkey('win', 'd')
        return "Minimized all windows."
    
    def minimize_current(self):
        """Minimize current window."""
        pyautogui.hotkey('win', 'down')
        return "Minimized current window."
    
    def maximize_current(self):
        """Maximize current window."""
        pyautogui.hotkey('win', 'up')
        return "Maximized current window."
    
    def close_current(self):
        """Close current window."""
        pyautogui.hotkey('alt', 'f4')
        return "Closed current window."
    
    def switch_window(self):
        """Switch to next window."""
        pyautogui.hotkey('alt', 'tab')
        return "Switched window."
    
    def snap_left(self):
        """Snap window to left half."""
        pyautogui.hotkey('win', 'left')
        return "Snapped window to left."
    
    def snap_right(self):
        """Snap window to right half."""
        pyautogui.hotkey('win', 'right')
        return "Snapped window to right."
    
    def new_desktop(self):
        """Create new virtual desktop."""
        pyautogui.hotkey('win', 'ctrl', 'd')
        return "Created new desktop."
    
    def task_view(self):
        """Open task view."""
        pyautogui.hotkey('win', 'tab')
        return "Opened task view."


class NewsReader:
    """Fetches and reads news headlines."""
    
    def get_headlines(self, count=5):
        """Get top news headlines (uses Google News RSS)."""
        try:
            import urllib.request
            import xml.etree.ElementTree as ET
            
            url = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
            
            with urllib.request.urlopen(url, timeout=5) as response:
                data = response.read()
            
            root = ET.fromstring(data)
            headlines = []
            
            for item in root.findall('.//item')[:count]:
                title = item.find('title')
                if title is not None:
                    # Clean up the title
                    text = title.text
                    if ' - ' in text:
                        text = text.rsplit(' - ', 1)[0]
                    headlines.append(text)
            
            return headlines
        except Exception as e:
            return [f"Could not fetch news: {e}"]
    
    def read_headlines(self, count=3):
        """Get headlines as a readable string."""
        headlines = self.get_headlines(count)
        if not headlines:
            return "No news available right now."
        
        response = "Here are the top headlines: "
        for i, headline in enumerate(headlines, 1):
            response += f"{i}. {headline}. "
        
        return response


class WhatsAppMessenger:
    """Send WhatsApp messages via WhatsApp Web."""
    
    def __init__(self, contacts_file='memory/whatsapp_contacts.json'):
        self.contacts_file = contacts_file
        self.contacts = {}
        self.load_contacts()
    
    def load_contacts(self):
        """Load saved contacts from file."""
        try:
            if os.path.exists(self.contacts_file):
                with open(self.contacts_file, 'r') as f:
                    self.contacts = json.load(f)
        except:
            self.contacts = {}
    
    def save_contacts(self):
        """Save contacts to file."""
        try:
            os.makedirs(os.path.dirname(self.contacts_file), exist_ok=True)
            with open(self.contacts_file, 'w') as f:
                json.dump(self.contacts, f, indent=2)
        except:
            pass
    
    def add_contact(self, name, phone_number):
        """Add a contact with name and phone number."""
        # Clean phone number (remove spaces, dashes)
        phone = ''.join(c for c in phone_number if c.isdigit() or c == '+')
        if not phone.startswith('+'):
            phone = '+91' + phone  # Default to India country code
        
        self.contacts[name.lower()] = phone
        self.save_contacts()
        return f"Saved contact: {name} ({phone})"
    
    def get_phone_number(self, name):
        """Get phone number for a contact name."""
        return self.contacts.get(name.lower())
    
    def send_message(self, recipient, message):
        """Send a WhatsApp message via WhatsApp Web.
        
        Args:
            recipient: Phone number (with country code) or contact name
            message: Message to send
        """
        import webbrowser
        import urllib.parse
        
        # Check if recipient is a saved contact name
        phone = self.get_phone_number(recipient)
        if not phone:
            # Assume it's a phone number
            phone = ''.join(c for c in recipient if c.isdigit() or c == '+')
            if not phone.startswith('+'):
                phone = '+91' + phone
        
        # Encode message for URL
        encoded_message = urllib.parse.quote(message)
        
        # WhatsApp Web URL with pre-filled message
        url = f"https://web.whatsapp.com/send?phone={phone}&text={encoded_message}"
        
        # Open in browser
        webbrowser.open(url)
        
        # Wait for page to load, then press Enter to send
        time.sleep(8)  # Wait for WhatsApp Web to load
        
        try:
            # Press Enter to send the message
            pyautogui.press('enter')
            return f"Sent message to {recipient}: {message[:50]}..."
        except:
            return f"Opened WhatsApp Web for {recipient}. Please press Enter to send."
    
    def open_whatsapp_web(self):
        """Open WhatsApp Web."""
        import webbrowser
        webbrowser.open("https://web.whatsapp.com")
        return "Opening WhatsApp Web. Please scan QR code if not logged in."


# Test if run directly
if __name__ == "__main__":
    print("Testing utilities...")
    
    calc = Calculator()
    print(calc.calculate("25 times 4"))
    print(calc.calculate("100 divided by 5"))
    
    vol = VolumeController()
    print(f"Current volume: {vol.get_volume()}%")
    
    news = NewsReader()
    print(news.read_headlines(2))
    
    whatsapp = WhatsAppMessenger()
    print(f"WhatsApp contacts: {len(whatsapp.contacts)}")
    
    print("All utilities loaded OK!")
