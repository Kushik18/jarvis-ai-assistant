"""
JARVIS Face Training Script
Captures user's face and creates a face encoding model.

Usage:
    python scripts/train_face.py
    
Requirements:
    - Webcam connected
    - Good lighting
    - Look directly at the camera
"""

import cv2
import pickle
import os
import sys

# Check for face_recognition
try:
    import face_recognition
except ImportError:
    print("Error: face_recognition library not installed.")
    print("Install it with: pip install face_recognition")
    print("Note: You may also need to install dlib first.")
    sys.exit(1)

print("=" * 50)
print("  JARVIS Face Model Training")
print("=" * 50)
print()
print("Instructions:")
print("1. Look directly at the webcam")
print("2. Ensure good lighting on your face")
print("3. Keep your face steady")
print("4. The program will automatically capture when a face is detected")
print("5. Press 'Q' to quit without saving")
print()

# Path to save the encoding
MODELS_DIR = 'models'
if not os.path.exists(MODELS_DIR):
    os.makedirs(MODELS_DIR)

ENCODING_FILE_PATH = os.path.join(MODELS_DIR, 'user_face_encoding.pkl')

# Open webcam
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Error: Could not access webcam.")
    print("Make sure a webcam is connected and not in use by another application.")
    sys.exit(1)

face_encoding = None
capture_count = 0
required_captures = 5  # Capture multiple frames for better encoding

print("Webcam opened. Please look at the camera...")

while True:
    ret, frame = cap.read()
    if not ret:
        print("Error: Could not read from webcam.")
        break
    
    # Convert to RGB for face_recognition
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    # Detect faces
    face_locations = face_recognition.face_locations(rgb_frame)
    
    # Display frame with face detection
    display_frame = frame.copy()
    
    if face_locations:
        # Draw rectangle around face
        for (top, right, bottom, left) in face_locations:
            cv2.rectangle(display_frame, (left, top), (right, bottom), (0, 255, 0), 2)
            cv2.putText(display_frame, f"Capturing... ({capture_count}/{required_captures})", 
                       (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Get encoding
        encodings = face_recognition.face_encodings(rgb_frame, face_locations)
        
        if encodings:
            if face_encoding is None:
                face_encoding = encodings[0]
            else:
                # Average with previous encodings for better accuracy
                face_encoding = (face_encoding * capture_count + encodings[0]) / (capture_count + 1)
            
            capture_count += 1
            print(f"Captured frame {capture_count}/{required_captures}")
            
            if capture_count >= required_captures:
                # Save the encoding
                with open(ENCODING_FILE_PATH, 'wb') as f:
                    pickle.dump(face_encoding, f)
                print()
                print("=" * 50)
                print(f"✓ SUCCESS! Face encoding saved to: {ENCODING_FILE_PATH}")
                print("=" * 50)
                break
    else:
        cv2.putText(display_frame, "No face detected - look at camera", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    
    # Show frame
    cv2.imshow('JARVIS Face Training - Press Q to quit', display_frame)
    
    # Check for quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        print("Training cancelled by user.")
        break

# Cleanup
cap.release()
cv2.destroyAllWindows()

if face_encoding is None or capture_count < required_captures:
    print()
    print("Training incomplete. Please try again with better conditions.")
else:
    print()
    print("Face training complete!")
    print("JARVIS will now recognize your face for authentication.")
