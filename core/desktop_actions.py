"""
JARVIS Desktop Actions - Enhanced
Handles system control: opening/closing apps, typing, web search, folder management.
"""

import os
import subprocess
import webbrowser
import json
import time
import psutil
import pyautogui
from datetime import datetime


class DesktopActions:
    def __init__(self, app_paths_file='memory/app_paths.json'):
        # Load application paths from JSON file
        self.app_paths = {}
        try:
            if os.path.exists(app_paths_file):
                with open(app_paths_file, 'r') as f:
                    self.app_paths = json.load(f)
                print(f"Loaded {len(self.app_paths)} application paths.")
            else:
                print(f"Warning: {app_paths_file} not found. No apps configured.")
        except Exception as e:
            print(f"Could not load app paths: {e}")
        
        # Common folder locations
        self.common_folders = {
            "desktop": os.path.join(os.path.expanduser("~"), "Desktop"),
            "documents": os.path.join(os.path.expanduser("~"), "Documents"),
            "downloads": os.path.join(os.path.expanduser("~"), "Downloads"),
            "pictures": os.path.join(os.path.expanduser("~"), "Pictures"),
            "music": os.path.join(os.path.expanduser("~"), "Music"),
            "videos": os.path.join(os.path.expanduser("~"), "Videos"),
            "jarvis": "D:\\Jarvis",
        }
    
    def open_application(self, app_name):
        """Open an application by name."""
        app_name_lower = app_name.lower().strip()
        
        if app_name_lower in self.app_paths:
            path = self.app_paths[app_name_lower]
            try:
                if path.endswith('.lnk'):
                    os.startfile(path)
                else:
                    subprocess.Popen([path])
                return f"Opening {app_name}."
            except Exception as e:
                return f"Sorry, I couldn't open {app_name}. Error: {e}"
        
        # Try partial match
        for key, path in self.app_paths.items():
            if app_name_lower in key or key in app_name_lower:
                try:
                    if path.endswith('.lnk'):
                        os.startfile(path)
                    else:
                        subprocess.Popen([path])
                    return f"Opening {key}."
                except Exception as e:
                    return f"Sorry, I couldn't open {key}. Error: {e}"
        
        return f"I don't have a path configured for {app_name}."
    
    def open_folder_in_vscode(self, folder_path):
        """Open a folder in VS Code."""
        # Resolve common folder names
        folder_lower = folder_path.lower().strip()
        
        if folder_lower in self.common_folders:
            folder_path = self.common_folders[folder_lower]
        
        # Check if folder exists
        if not os.path.exists(folder_path):
            # Try to find it in common locations
            for name, path in self.common_folders.items():
                potential_path = os.path.join(path, folder_path)
                if os.path.exists(potential_path):
                    folder_path = potential_path
                    break
        
        if os.path.exists(folder_path):
            try:
                subprocess.Popen(["code", folder_path], shell=True)
                return f"Opening {folder_path} in VS Code."
            except Exception as e:
                return f"Error opening folder in VS Code: {e}"
        else:
            return f"Folder not found: {folder_path}"
    
    def open_file_in_word(self, file_path):
        """Open a file in Microsoft Word."""
        # Check common locations if just filename given
        if not os.path.exists(file_path):
            for name, folder in self.common_folders.items():
                potential_path = os.path.join(folder, file_path)
                if os.path.exists(potential_path):
                    file_path = potential_path
                    break
        
        if os.path.exists(file_path):
            try:
                os.startfile(file_path)
                return f"Opening {file_path} in Word."
            except Exception as e:
                return f"Error opening file: {e}"
        else:
            # Create new Word document
            try:
                word_path = self.app_paths.get("word") or self.app_paths.get("microsoft word")
                if word_path:
                    os.startfile(word_path)
                    return "Opening Microsoft Word."
                else:
                    subprocess.Popen(["start", "winword"], shell=True)
                    return "Opening Microsoft Word."
            except:
                return "Could not open Microsoft Word."
    
    def open_folder_in_explorer(self, folder_path):
        """Open a folder in File Explorer."""
        folder_lower = folder_path.lower().strip()
        
        if folder_lower in self.common_folders:
            folder_path = self.common_folders[folder_lower]
        
        if os.path.exists(folder_path):
            subprocess.Popen(["explorer", folder_path])
            return f"Opening {folder_path} in File Explorer."
        else:
            return f"Folder not found: {folder_path}"
    
    def type_text(self, text, delay=0.5):
        """Type text into the currently active window."""
        time.sleep(delay)  # Wait for app to be ready
        try:
            pyautogui.typewrite(text, interval=0.02) if text.isascii() else pyautogui.write(text)
            return f"Typed: {text[:50]}..." if len(text) > 50 else f"Typed: {text}"
        except Exception as e:
            # Fallback for non-ASCII characters
            try:
                import pyperclip
                pyperclip.copy(text)
                pyautogui.hotkey('ctrl', 'v')
                return f"Pasted: {text[:50]}..." if len(text) > 50 else f"Pasted: {text}"
            except:
                return f"Error typing text: {e}"
    
    def write_in_app(self, app_name, text):
        """Open an app and type text into it."""
        # First open the app
        result = self.open_application(app_name)
        
        # Wait for app to open
        time.sleep(2)
        
        # Type the text
        type_result = self.type_text(text, delay=0.5)
        
        return f"{result} {type_result}"
    
    def close_application(self, app_name):
        """Close an application by process name."""
        app_name_lower = app_name.lower().strip()
        
        process_mappings = {
            "chrome": "chrome.exe",
            "google chrome": "chrome.exe",
            "edge": "msedge.exe",
            "microsoft edge": "msedge.exe",
            "word": "WINWORD.EXE",
            "microsoft word": "WINWORD.EXE",
            "excel": "EXCEL.EXE",
            "microsoft excel": "EXCEL.EXE",
            "powerpoint": "POWERPNT.EXE",
            "vscode": "Code.exe",
            "visual studio code": "Code.exe",
            "code": "Code.exe",
            "notepad": "notepad.exe",
        }
        
        target_process = process_mappings.get(app_name_lower, f"{app_name_lower}.exe")
        
        found = False
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if proc.info['name'].lower() == target_process.lower():
                    p = psutil.Process(proc.info['pid'])
                    p.terminate()
                    found = True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        if found:
            return f"Closed {app_name}."
        else:
            return f"Could not find {app_name} running."
    
    def search_web(self, query):
        """Search the web using Google."""
        url = f"https://www.google.com/search?q={query}"
        webbrowser.open(url)
        return f"Searching for: {query}"
    
    def search_youtube(self, query):
        """Search on YouTube."""
        url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
        webbrowser.open(url)
        return f"Searching YouTube for: {query}"
    
    def open_website(self, url):
        """Open a specific website."""
        # Common website shortcuts
        websites = {
            "google": "https://www.google.com",
            "youtube": "https://www.youtube.com",
            "gmail": "https://mail.google.com",
            "github": "https://github.com",
            "stackoverflow": "https://stackoverflow.com",
            "chatgpt": "https://chat.openai.com",
            "gemini": "https://gemini.google.com",
            "wikipedia": "https://www.wikipedia.org",
            "amazon": "https://www.amazon.in",
            "flipkart": "https://www.flipkart.com",
        }
        
        url_lower = url.lower().strip()
        
        if url_lower in websites:
            url = websites[url_lower]
        elif not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        webbrowser.open(url)
        return f"Opening {url}"
    
    def system_command(self, command):
        """Execute system commands."""
        command_lower = command.lower()
        
        if "lock" in command_lower:
            os.system("rundll32.exe user32.dll,LockWorkStation")
            return "Locking the screen."
        elif "shutdown" in command_lower:
            os.system("shutdown /s /t 5")
            return "Shutting down in 5 seconds."
        elif "restart" in command_lower or "reboot" in command_lower:
            os.system("shutdown /r /t 5")
            return "Restarting in 5 seconds."
        elif "sleep" in command_lower:
            os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
            return "Going to sleep."
        
        return "Unknown system command."
    
    def take_screenshot(self):
        """Take a screenshot and save to Desktop."""
        try:
            screenshot = pyautogui.screenshot()
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            save_path = os.path.join(os.path.expanduser("~"), "Desktop", f"screenshot_{timestamp}.png")
            screenshot.save(save_path)
            return f"Screenshot saved to Desktop."
        except Exception as e:
            return f"Failed to take screenshot: {e}"
    
    def get_system_info(self):
        """Get current system information."""
        cpu = psutil.cpu_percent()
        memory = psutil.virtual_memory()
        return {
            "cpu_percent": cpu,
            "memory_percent": memory.percent,
            "memory_used_gb": round(memory.used / (1024**3), 2),
            "memory_total_gb": round(memory.total / (1024**3), 2)
        }
    
    def get_time(self):
        """Get current time."""
        return datetime.now().strftime("%I:%M %p")
    
    def get_date(self):
        """Get current date."""
        return datetime.now().strftime("%A, %B %d, %Y")
    
    def new_file_in_vscode(self, filename=None):
        """Create a new file in VS Code."""
        try:
            subprocess.Popen(["code", "-n"], shell=True)
            time.sleep(1)
            if filename:
                pyautogui.hotkey('ctrl', 'n')
                time.sleep(0.5)
            return "Opened new VS Code window."
        except Exception as e:
            return f"Error: {e}"


# Test if run directly
if __name__ == "__main__":
    actions = DesktopActions()
    print(f"Configured apps: {list(actions.app_paths.keys())[:5]}")
    print(f"Current time: {actions.get_time()}")
