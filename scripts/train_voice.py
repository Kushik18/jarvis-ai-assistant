"""
JARVIS Voice Training Script
Records user's voice and creates a voice embedding model.

Usage:
    python scripts/train_voice.py
    
Requirements:
    - Microphone connected
    - Quiet environment
    - Speak normally as you would to the assistant
"""

import os
import sys
import wave

# Check for dependencies
try:
    import pyaudio
except ImportError:
    print("Error: pyaudio not installed.")
    print("Install it with: pip install pyaudio")
    sys.exit(1)

try:
    import numpy as np
    from resemblyzer import VoiceEncoder, preprocess_wav
except ImportError:
    print("Error: resemblyzer not installed.")
    print("Install it with: pip install resemblyzer")
    sys.exit(1)

print("=" * 50)
print("  JARVIS Voice Model Training")
print("=" * 50)
print()
print("Instructions:")
print("1. Find a quiet environment")
print("2. Speak normally at your regular volume")
print("3. You will record for 5 seconds")
print("4. Say anything - introduce yourself, read something, etc.")
print()

# Configuration
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000
CHUNK = 1024
RECORD_SECONDS = 5
TEMP_WAV_FILE = "temp_training_voice.wav"

MODELS_DIR = 'models'
if not os.path.exists(MODELS_DIR):
    os.makedirs(MODELS_DIR)

EMBEDDING_FILE_PATH = os.path.join(MODELS_DIR, 'user_voice_embedding.npy')

# Initialize PyAudio
audio = pyaudio.PyAudio()

# Check for microphone
try:
    default_device = audio.get_default_input_device_info()
    print(f"Using microphone: {default_device['name']}")
except:
    print("Error: No microphone detected.")
    audio.terminate()
    sys.exit(1)

print()
input("Press Enter to start recording...")
print()

# Start recording
try:
    stream = audio.open(
        format=FORMAT,
        channels=CHANNELS,
        rate=RATE,
        input=True,
        frames_per_buffer=CHUNK
    )
except Exception as e:
    print(f"Error opening audio stream: {e}")
    audio.terminate()
    sys.exit(1)

print("🎙️  Recording... Speak now!")
print()

# Record audio
frames = []
for i in range(0, int(RATE / CHUNK * RECORD_SECONDS)):
    try:
        data = stream.read(CHUNK, exception_on_overflow=False)
        frames.append(data)
        
        # Progress indicator
        progress = int((i / (RATE / CHUNK * RECORD_SECONDS)) * 20)
        print(f"\r[{'█' * progress}{'░' * (20 - progress)}] {int((i / (RATE / CHUNK * RECORD_SECONDS)) * 100)}%", end="")
    except Exception as e:
        print(f"\nRecording error: {e}")
        break

print("\n")
print("✓ Recording finished!")
print()

# Stop and close stream
stream.stop_stream()
stream.close()
audio.terminate()

# Save to WAV file
print("Processing audio...")
wf = wave.open(TEMP_WAV_FILE, 'wb')
wf.setnchannels(CHANNELS)
wf.setsampwidth(pyaudio.PyAudio().get_sample_size(FORMAT))
wf.setframerate(RATE)
wf.writeframes(b''.join(frames))
wf.close()

# Generate voice embedding
print("Creating voice embedding...")
try:
    encoder = VoiceEncoder()
    wav = preprocess_wav(TEMP_WAV_FILE)
    embedding = encoder.embed_utterance(wav)
    
    # Save embedding
    np.save(EMBEDDING_FILE_PATH, embedding)
    
    print()
    print("=" * 50)
    print(f"✓ SUCCESS! Voice embedding saved to: {EMBEDDING_FILE_PATH}")
    print("=" * 50)
    
except Exception as e:
    print(f"Error creating embedding: {e}")
    print("Please try again with clearer audio.")

finally:
    # Clean up temporary file
    if os.path.exists(TEMP_WAV_FILE):
        os.remove(TEMP_WAV_FILE)

print()
print("Voice training complete!")
print("JARVIS will now recognize your voice for authentication.")
