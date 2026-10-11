"""
JARVIS AI Brain - Ollama (Local) + Gemini (Cloud) Integration
Uses Ollama for local, free, no-API-key AI responses.
Falls back to Gemini when Ollama is unavailable.
"""

import warnings
warnings.filterwarnings("ignore", category=FutureWarning)

import time
from configparser import ConfigParser


class AIBrain:
    def __init__(self, config_path='config.ini'):
        config = ConfigParser()
        config.read(config_path)
        
        # System prompt for JARVIS personality
        self.system_prompt = """You are JARVIS, a highly intelligent and sophisticated AI assistant. 
You speak in a refined, professional manner with a touch of British wit. 
You are helpful, concise, and always aim to provide the most useful response.
You address your user respectfully and are always ready to assist with any task.
Keep responses brief but informative - aim for 1-3 sentences for simple queries.
For complex questions, be thorough but organized."""
        
        # Conversation history for context
        self.conversation_history = []
        
        # Rate limit handling
        self.last_request_time = 0
        self.min_request_interval = 1.0
        
        # ===== OLLAMA (Local) =====
        self.ollama_available = False
        self.ollama_model = config.get('AI', 'OLLAMA_MODEL', fallback='llama3.2')
        self._check_ollama()
        
        # ===== GEMINI (Cloud Fallback) =====
        self.gemini_available = False
        self.gemini_api_key = config.get('API_KEYS', 'GEMINI_API_KEY', fallback='')
        if self.gemini_api_key:
            self._setup_gemini()
        
        # Report status
        if self.ollama_available:
            print(f"AI Brain: Using Ollama ({self.ollama_model}) - LOCAL, FREE, NO LIMITS")
        elif self.gemini_available:
            print(f"AI Brain: Using Gemini (cloud) - requires internet")
        else:
            print("AI Brain: WARNING - No AI backend available!")
    
    def _check_ollama(self):
        """Check if Ollama is running and has a model available."""
        try:
            import ollama
            # Try to list models to check if Ollama is running
            models = ollama.list()
            available_models = [m.model for m in models.models] if models.models else []
            
            if available_models:
                # Check if preferred model is available
                if any(self.ollama_model in m for m in available_models):
                    self.ollama_available = True
                    print(f"Ollama: Found model '{self.ollama_model}'")
                else:
                    # Use first available model
                    self.ollama_model = available_models[0]
                    self.ollama_available = True
                    print(f"Ollama: Using available model '{self.ollama_model}'")
            else:
                print("Ollama: Running but no models found. Run: ollama pull llama3.2")
        except Exception as e:
            print(f"Ollama: Not available ({e}). Using Gemini instead.")
    
    def _setup_gemini(self):
        """Setup Gemini as cloud fallback."""
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.gemini_api_key)
            
            self.model_name = 'gemini-2.0-flash'
            self.fallback_model_name = 'gemini-1.5-flash'
            self.gemini_model = genai.GenerativeModel(self.model_name)
            self.gemini_fallback = genai.GenerativeModel(self.fallback_model_name)
            self.gemini_chat = self.gemini_model.start_chat(history=[])
            self.gemini_available = True
        except Exception as e:
            print(f"Gemini setup failed: {e}")
    
    def _build_context(self):
        """Build context from recent conversation history."""
        if not self.conversation_history:
            return ""
        
        recent = self.conversation_history[-6:]
        context = "\n".join([f"{msg['role']}: {msg['content']}" for msg in recent])
        return f"\nRecent conversation:\n{context}\n"
    
    def _ask_ollama(self, prompt):
        """Get response from Ollama (local)."""
        import ollama
        
        context = self._build_context()
        full_prompt = f"{self.system_prompt}\n{context}\nUser's current request: {prompt}"
        
        response = ollama.chat(
            model=self.ollama_model,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": prompt}
            ]
        )
        return response['message']['content'].strip()
    
    def _ask_gemini(self, prompt, retries=3):
        """Get response from Gemini (cloud)."""
        import google.generativeai as genai
        
        context = self._build_context()
        full_prompt = f"{self.system_prompt}\n{context}\nUser's current request: {prompt}"
        
        for attempt in range(retries):
            try:
                self.last_request_time = time.time()
                
                try:
                    response = self.gemini_chat.send_message(full_prompt)
                    return response.text.strip()
                except Exception as e:
                    if "quota" in str(e).lower() or "rate" in str(e).lower():
                        print(f"Rate limit on {self.model_name}, trying {self.fallback_model_name}...")
                        fallback_chat = self.gemini_fallback.start_chat(history=[])
                        response = fallback_chat.send_message(full_prompt)
                        return response.text.strip()
                    else:
                        raise e
                        
            except Exception as e:
                error_str = str(e).lower()
                if "quota" in error_str or "rate" in error_str or "resource" in error_str:
                    wait_time = (attempt + 1) * 5
                    print(f"Rate limit hit, waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                    continue
                else:
                    raise e
        
        return None
    
    def get_response(self, prompt):
        """Get AI response - tries Ollama first, then Gemini."""
        
        # Add to history
        self.conversation_history.append({"role": "User", "content": prompt})
        
        # Rate limit protection
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_request_interval:
            time.sleep(self.min_request_interval - elapsed)
        
        answer = None
        
        # Try Ollama first (local, free, no limits)
        if self.ollama_available:
            try:
                answer = self._ask_ollama(prompt)
            except Exception as e:
                print(f"Ollama error: {e}, falling back to Gemini...")
        
        # Fallback to Gemini
        if not answer and self.gemini_available:
            try:
                answer = self._ask_gemini(prompt)
            except Exception as e:
                print(f"Gemini error: {e}")
        
        # If both fail
        if not answer:
            answer = "I'm having trouble connecting to my AI backend. Please check if Ollama is running (ollama serve) or your Gemini API key is valid."
        
        # Store response in history
        self.conversation_history.append({"role": "JARVIS", "content": answer})
        
        return answer
    
    def clear_history(self):
        """Clear conversation history and start fresh."""
        self.conversation_history = []
        if self.gemini_available:
            import google.generativeai as genai
            self.gemini_chat = self.gemini_model.start_chat(history=[])
        return "Conversation history cleared, sir."
    
    def get_active_backend(self):
        """Return which AI backend is currently active."""
        if self.ollama_available:
            return f"Ollama ({self.ollama_model}) - Local"
        elif self.gemini_available:
            return "Gemini - Cloud"
        return "None"


# Test the brain if run directly
if __name__ == "__main__":
    brain = AIBrain()
    print(f"Active backend: {brain.get_active_backend()}")
    print("JARVIS AI Brain initialized. Testing...")
    response = brain.get_response("Hello JARVIS, introduce yourself briefly.")
    print(f"JARVIS: {response}")
