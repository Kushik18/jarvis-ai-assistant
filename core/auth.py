"""
JARVIS Authentication Module
Handles face recognition and voice verification (both optional).
"""

import os
import pickle
import numpy as np

# Face recognition imports (optional)
try:
    import cv2
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False
    print("Note: face_recognition not available. Face auth disabled.")

# Voice verification imports (optional)
try:
    from resemblyzer import VoiceEncoder, preprocess_wav
    VOICE_VERIFICATION_AVAILABLE = True
except ImportError:
    VOICE_VERIFICATION_AVAILABLE = False
    print("Note: resemblyzer not available. Voice verification disabled.")


class Authenticator:
    def __init__(self, 
                 face_model_path='models/user_face_encoding.pkl',
                 voice_model_path='models/user_voice_embedding.npy'):
        
        self.face_model_path = face_model_path
        self.voice_model_path = voice_model_path
        
        self.known_face_encoding = None
        self.known_voice_embedding = None
        self.voice_encoder = None
        
        self.face_auth_status = False
        self.face_auth_available = False
        self.voice_auth_available = False
        
        # Load Face Model if available
        if FACE_RECOGNITION_AVAILABLE and os.path.exists(face_model_path):
            try:
                with open(face_model_path, 'rb') as f:
                    self.known_face_encoding = pickle.load(f)
                self.face_auth_available = True
                print("Face model loaded successfully.")
            except Exception as e:
                print(f"Could not load face model: {e}")
        
        # Load Voice Model if available
        if VOICE_VERIFICATION_AVAILABLE and os.path.exists(voice_model_path):
            try:
                self.known_voice_embedding = np.load(voice_model_path)
                self.voice_encoder = VoiceEncoder()
                self.voice_auth_available = True
                print("Voice model loaded successfully.")
            except Exception as e:
                print(f"Could not load voice model: {e}")
    
    def is_face_auth_available(self):
        """Check if face authentication is set up."""
        return self.face_auth_available and FACE_RECOGNITION_AVAILABLE
    
    def is_voice_auth_available(self):
        """Check if voice authentication is set up."""
        return self.voice_auth_available and VOICE_VERIFICATION_AVAILABLE
    
    def verify_face(self, frame):
        """Verifies face against the known encoding."""
        if not self.is_face_auth_available():
            # If face auth not available, auto-authorize
            self.face_auth_status = True
            return True, "AUTH_BYPASSED"
        
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            
            if not face_locations:
                self.face_auth_status = False
                return False, "NO_FACE_DETECTED"
            
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
            
            for face_encoding in face_encodings:
                matches = face_recognition.compare_faces(
                    [self.known_face_encoding], 
                    face_encoding, 
                    tolerance=0.5
                )
                if True in matches:
                    self.face_auth_status = True
                    return True, "AUTHORIZED"
            
            self.face_auth_status = False
            return False, "UNAUTHORIZED"
            
        except Exception as e:
            print(f"Face verification error: {e}")
            self.face_auth_status = False
            return False, f"ERROR: {e}"
    
    def verify_voice(self, wav_file_path):
        """Verifies voice against the known embedding."""
        if not self.is_voice_auth_available():
            # If voice auth not available, auto-pass
            return True
        
        try:
            wav = preprocess_wav(wav_file_path)
            embedding = self.voice_encoder.embed_utterance(wav)
            
            # Compare embeddings using cosine similarity
            similarity = np.dot(self.known_voice_embedding, embedding) / (
                np.linalg.norm(self.known_voice_embedding) * np.linalg.norm(embedding)
            )
            
            print(f"Voice similarity: {similarity:.2f}")
            return similarity > 0.80  # Threshold
            
        except Exception as e:
            print(f"Voice verification error: {e}")
            return True  # Fail open for usability
    
    def bypass_authentication(self):
        """Manually bypass authentication (for testing/demo)."""
        self.face_auth_status = True
        return True, "AUTH_BYPASSED"


# Test if run directly
if __name__ == "__main__":
    auth = Authenticator()
    print(f"Face auth available: {auth.is_face_auth_available()}")
    print(f"Voice auth available: {auth.is_voice_auth_available()}")
