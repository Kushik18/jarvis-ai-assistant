"""
JARVIS Extra Features
Calendar, Timer, Brightness, Custom Commands, Battery Status
"""

import os
import json
import time
import threading
import subprocess
import winsound
from datetime import datetime, timedelta
import psutil

# For brightness control
try:
    import screen_brightness_control as sbc
    BRIGHTNESS_AVAILABLE = True
except ImportError:
    BRIGHTNESS_AVAILABLE = False


class CalendarManager:
    """Google Calendar integration."""
    
    def __init__(self, credentials_file='memory/calendar_credentials.json', 
                 token_file='memory/calendar_token.pickle'):
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.service = None
        self.SCOPES = ['https://www.googleapis.com/auth/calendar.readonly',
                       'https://www.googleapis.com/auth/calendar.events']
        self.is_authenticated = False
        self._load_token()
    
    def _load_token(self):
        """Load saved token if it exists."""
        try:
            import pickle
            if os.path.exists(self.token_file):
                with open(self.token_file, 'rb') as token:
                    creds = pickle.load(token)
                    if creds and creds.valid:
                        self._build_service(creds)
                        return
                    elif creds and creds.expired and creds.refresh_token:
                        from google.auth.transport.requests import Request
                        creds.refresh(Request())
                        self._save_token(creds)
                        self._build_service(creds)
        except Exception as e:
            print(f"Calendar token load error: {e}")
    
    def _save_token(self, creds):
        """Save credentials token."""
        try:
            import pickle
            os.makedirs(os.path.dirname(self.token_file), exist_ok=True)
            with open(self.token_file, 'wb') as token:
                pickle.dump(creds, token)
        except:
            pass
    
    def _build_service(self, creds):
        """Build the Calendar API service."""
        try:
            from googleapiclient.discovery import build
            self.service = build('calendar', 'v3', credentials=creds)
            self.is_authenticated = True
        except Exception as e:
            print(f"Calendar service build error: {e}")
    
    def authenticate(self):
        """Authenticate with Calendar API."""
        if not os.path.exists(self.credentials_file):
            return ("To use Calendar, set up credentials at Google Cloud Console "
                    f"and save to {self.credentials_file}")
        
        try:
            from google_auth_oauthlib.flow import InstalledAppFlow
            flow = InstalledAppFlow.from_client_secrets_file(
                self.credentials_file, self.SCOPES
            )
            creds = flow.run_local_server(port=0)
            self._save_token(creds)
            self._build_service(creds)
            return "Calendar authentication successful!"
        except Exception as e:
            return f"Calendar authentication failed: {e}"
    
    def get_upcoming_events(self, count=5):
        """Get upcoming calendar events."""
        if not self.is_authenticated:
            return []
        
        try:
            now = datetime.utcnow().isoformat() + 'Z'
            events_result = self.service.events().list(
                calendarId='primary', timeMin=now,
                maxResults=count, singleEvents=True,
                orderBy='startTime'
            ).execute()
            return events_result.get('items', [])
        except Exception as e:
            print(f"Calendar error: {e}")
            return []
    
    def read_events_summary(self, count=3):
        """Get readable summary of upcoming events."""
        if not self.is_authenticated:
            return "Calendar is not connected. Say 'authenticate calendar' to set up."
        
        events = self.get_upcoming_events(count)
        if not events:
            return "No upcoming events found."
        
        response = f"You have {len(events)} upcoming event{'s' if len(events) > 1 else ''}. "
        for event in events:
            start = event['start'].get('dateTime', event['start'].get('date'))
            summary = event.get('summary', 'No title')
            
            # Parse and format time
            try:
                if 'T' in start:
                    dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                    time_str = dt.strftime("%I:%M %p on %B %d")
                else:
                    dt = datetime.strptime(start, "%Y-%m-%d")
                    time_str = dt.strftime("%B %d")
            except:
                time_str = start
            
            response += f"{summary} at {time_str}. "
        
        return response
    
    def create_event(self, title, start_time, duration_hours=1):
        """Create a calendar event."""
        if not self.is_authenticated:
            return "Calendar not authenticated."
        
        try:
            end_time = start_time + timedelta(hours=duration_hours)
            event = {
                'summary': title,
                'start': {'dateTime': start_time.isoformat(), 'timeZone': 'Asia/Kolkata'},
                'end': {'dateTime': end_time.isoformat(), 'timeZone': 'Asia/Kolkata'},
            }
            self.service.events().insert(calendarId='primary', body=event).execute()
            return f"Created event: {title} at {start_time.strftime('%I:%M %p')}"
        except Exception as e:
            return f"Could not create event: {e}"


class TimerManager:
    """Manages timers with alarm sounds."""
    
    def __init__(self):
        self.active_timers = []
        self.timer_id = 0
    
    def set_timer(self, minutes, message="Timer complete!", callback=None):
        """Set a timer for specified minutes."""
        self.timer_id += 1
        timer_info = {
            'id': self.timer_id,
            'minutes': minutes,
            'message': message,
            'end_time': datetime.now() + timedelta(minutes=minutes)
        }
        self.active_timers.append(timer_info)
        
        def timer_thread():
            time.sleep(minutes * 60)
            self._play_alarm()
            if callback:
                callback(f"Timer: {message}")
            # Remove from active timers
            self.active_timers = [t for t in self.active_timers if t['id'] != timer_info['id']]
        
        thread = threading.Thread(target=timer_thread, daemon=True)
        thread.start()
        
        return f"Timer set for {minutes} minute{'s' if minutes > 1 else ''}."
    
    def _play_alarm(self, duration=3):
        """Play alarm sound."""
        try:
            # Play Windows beep sound multiple times
            for _ in range(5):
                winsound.Beep(1000, 500)  # 1000 Hz for 500ms
                time.sleep(0.1)
        except:
            pass
    
    def get_active_timers(self):
        """Get list of active timers."""
        return self.active_timers.copy()
    
    def cancel_timer(self, timer_id=None):
        """Cancel a timer."""
        if timer_id:
            self.active_timers = [t for t in self.active_timers if t['id'] != timer_id]
        else:
            self.active_timers = []
        return "Timer cancelled."


class BrightnessController:
    """Controls screen brightness."""
    
    def __init__(self):
        self.available = BRIGHTNESS_AVAILABLE
        if not self.available:
            print("Note: screen_brightness_control not installed. Using fallback.")
    
    def get_brightness(self):
        """Get current brightness level."""
        if self.available:
            try:
                return sbc.get_brightness()[0]
            except:
                pass
        return -1
    
    def set_brightness(self, level):
        """Set brightness level (0-100)."""
        level = max(0, min(100, level))
        
        if self.available:
            try:
                sbc.set_brightness(level)
                return f"Brightness set to {level}%."
            except:
                pass
        
        # Fallback: use PowerShell
        try:
            script = f'(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{level})'
            subprocess.run(['powershell', '-Command', script], capture_output=True)
            return f"Brightness set to {level}%."
        except:
            return "Could not adjust brightness."
    
    def brightness_up(self, amount=10):
        """Increase brightness."""
        current = self.get_brightness()
        if current >= 0:
            return self.set_brightness(current + amount)
        return self.set_brightness(50 + amount)  # Assume 50% if can't read
    
    def brightness_down(self, amount=10):
        """Decrease brightness."""
        current = self.get_brightness()
        if current >= 0:
            return self.set_brightness(current - amount)
        return self.set_brightness(50 - amount)


class CustomCommandManager:
    """Manages custom user-defined commands."""
    
    def __init__(self, commands_file='memory/custom_commands.json'):
        self.commands_file = commands_file
        self.commands = {}
        self.load_commands()
    
    def load_commands(self):
        """Load custom commands from file."""
        try:
            if os.path.exists(self.commands_file):
                with open(self.commands_file, 'r') as f:
                    self.commands = json.load(f)
        except:
            self.commands = {}
    
    def save_commands(self):
        """Save custom commands to file."""
        try:
            os.makedirs(os.path.dirname(self.commands_file), exist_ok=True)
            with open(self.commands_file, 'w') as f:
                json.dump(self.commands, f, indent=2)
        except:
            pass
    
    def add_command(self, trigger, action):
        """Add a custom command.
        
        Args:
            trigger: The phrase to trigger (e.g., "good morning")
            action: The command to execute (e.g., "open chrome and read news")
        """
        self.commands[trigger.lower()] = action
        self.save_commands()
        return f"Custom command saved: When you say '{trigger}', I'll do '{action}'"
    
    def get_command(self, trigger):
        """Get action for a trigger phrase."""
        return self.commands.get(trigger.lower())
    
    def remove_command(self, trigger):
        """Remove a custom command."""
        if trigger.lower() in self.commands:
            del self.commands[trigger.lower()]
            self.save_commands()
            return f"Removed custom command: {trigger}"
        return f"No custom command found for: {trigger}"
    
    def list_commands(self):
        """List all custom commands."""
        if not self.commands:
            return "No custom commands saved."
        
        response = f"You have {len(self.commands)} custom command{'s' if len(self.commands) > 1 else ''}: "
        for trigger, action in list(self.commands.items())[:5]:
            response += f"'{trigger}' does '{action}'. "
        return response
    
    def check_trigger(self, text):
        """Check if text matches any custom command trigger."""
        text_lower = text.lower()
        for trigger in self.commands:
            if trigger in text_lower:
                return self.commands[trigger]
        return None


class BatteryMonitor:
    """Monitors battery status."""
    
    def get_battery_status(self):
        """Get current battery status."""
        try:
            battery = psutil.sensors_battery()
            if battery:
                percent = battery.percent
                plugged = battery.power_plugged
                
                status = f"Battery is at {percent}%"
                if plugged:
                    status += " and charging."
                else:
                    # Calculate time remaining
                    secs_left = battery.secsleft
                    if secs_left > 0:
                        hours = secs_left // 3600
                        mins = (secs_left % 3600) // 60
                        if hours > 0:
                            status += f", about {hours} hours and {mins} minutes remaining."
                        else:
                            status += f", about {mins} minutes remaining."
                    else:
                        status += "."
                
                return status
            else:
                return "No battery detected. You might be on a desktop computer."
        except Exception as e:
            return f"Could not read battery status: {e}"
    
    def get_battery_percent(self):
        """Get just the battery percentage."""
        try:
            battery = psutil.sensors_battery()
            return battery.percent if battery else -1
        except:
            return -1
    
    def is_charging(self):
        """Check if battery is charging."""
        try:
            battery = psutil.sensors_battery()
            return battery.power_plugged if battery else None
        except:
            return None


# Test if run directly
if __name__ == "__main__":
    print("Testing extras...")
    
    battery = BatteryMonitor()
    print(battery.get_battery_status())
    
    timer = TimerManager()
    print("Timer manager OK")
    
    brightness = BrightnessController()
    print(f"Brightness available: {brightness.available}")
    
    custom = CustomCommandManager()
    print(f"Custom commands: {len(custom.commands)}")
    
    calendar = CalendarManager()
    print(f"Calendar authenticated: {calendar.is_authenticated}")
    
    print("All extras loaded OK!")
