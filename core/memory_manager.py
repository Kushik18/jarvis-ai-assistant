"""
JARVIS Memory Manager
Handles persistent storage of user preferences and custom routines.
"""

import json
import os


class MemoryManager:
    def __init__(self, memory_file='memory/user_data.json'):
        self.memory_file = memory_file
        self.memory = self._load_memory()
    
    def _load_memory(self):
        """Load memory from JSON file."""
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading memory: {e}")
        
        # Create default memory structure
        default_memory = {
            "user_name": "KUSHI",
            "preferences": {
                "voice_speed": 175,
                "volume": 1.0
            },
            "custom_routines": {
                "start coding mode": [
                    "open vscode",
                    "open chrome"
                ],
                "start work mode": [
                    "open chrome",
                    "open gmail",
                    "open word"
                ],
                "good morning": [
                    "open chrome",
                    "open gmail"
                ]
            },
            "notes": [],
            "reminders": []
        }
        self._save_memory(default_memory)
        return default_memory
    
    def _save_memory(self, data=None):
        """Save memory to JSON file."""
        if data is None:
            data = self.memory
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.memory_file), exist_ok=True)
        
        with open(self.memory_file, 'w') as f:
            json.dump(data, f, indent=4)
    
    def get(self, key, default=None):
        """Get a value from memory."""
        return self.memory.get(key, default)
    
    def set(self, key, value):
        """Set a value in memory."""
        self.memory[key] = value
        self._save_memory()
    
    def get_routine(self, routine_name):
        """Get a custom routine by name."""
        routines = self.memory.get("custom_routines", {})
        return routines.get(routine_name.lower())
    
    def add_routine(self, routine_name, tasks):
        """Add or update a custom routine."""
        if "custom_routines" not in self.memory:
            self.memory["custom_routines"] = {}
        self.memory["custom_routines"][routine_name.lower()] = tasks
        self._save_memory()
        return f"Routine '{routine_name}' saved with {len(tasks)} tasks."
    
    def list_routines(self):
        """List all custom routines."""
        routines = self.memory.get("custom_routines", {})
        return list(routines.keys())
    
    def add_note(self, note):
        """Add a note to memory."""
        if "notes" not in self.memory:
            self.memory["notes"] = []
        self.memory["notes"].append({
            "content": note,
            "timestamp": self._get_timestamp()
        })
        self._save_memory()
        return "Note saved."
    
    def get_notes(self):
        """Get all notes."""
        return self.memory.get("notes", [])
    
    def _get_timestamp(self):
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def get_user_name(self):
        """Get user name."""
        return self.memory.get("user_name", "Sir")


# Test if run directly
if __name__ == "__main__":
    manager = MemoryManager()
    print(f"User name: {manager.get_user_name()}")
    print(f"Routines: {manager.list_routines()}")
    print(f"Coding mode routine: {manager.get_routine('start coding mode')}")
