# J.A.R.V.I.S — Just A Rather Very Intelligent System

> A voice-activated desktop assistant for Windows: wake word or hotkey, local LLM answers through Ollama with Gemini as the fallback, Gmail and Calendar, and OS automation, behind a custom-painted PyQt5 HUD.

![The JARVIS window: system status, live CPU, RAM and battery, the animated HUD, and the console log](docs/interface.jpg)

---

## 📌 Table of Contents
1. [Project Overview](#1-project-overview)
2. [System Architecture](#2-system-architecture)
3. [AI Integration](#3-ai-integration)
4. [Functional Capabilities](#4-functional-capabilities)
5. [Technical Stack](#5-technical-stack)
6. [Performance](#6-performance)
7. [Security](#7-security)
8. [Future Improvements](#8-future-improvements)

---

## 1. Project Overview

### Core Objective
JARVIS is designed to replace fragmented productivity tools with a single, always-on, voice-controlled AI assistant that can:
- Execute OS-level commands via natural language
- Maintain contextual conversation across sessions
- Integrate with cloud services (Gmail, Google Calendar) with zero manual navigation
- Operate fully offline using a local LLM

### How JARVIS Differs from Simple Chatbot Systems

| Dimension | Simple Chatbot | JARVIS |
|-----------|---------------|--------|
| Interface | Web/Text only | Voice + Iron Man HUD GUI |
| AI Backend | Cloud-only API | Local (Ollama) + Cloud (Gemini) with auto-fallback |
| OS Integration | None | Full Windows automation (launch apps, control windows, shutdown, sleep) |
| Memory | Stateless | Conversation history + user profile in JSON |
| Google Services | None | Gmail reading + Google Calendar access (OAuth2) |
| Media/Hardware | None | Volume, brightness, battery, media playback |
| Wake Word | N/A | "Hey Jarvis" passive listening (or hotkey `J`) |

---

## 2. System Architecture

### High-Level Component Map
```
User Input (Voice / Hotkey)
        │
        ▼
┌───────────────────┐
│  WakeWordListener │  ← Passive microphone thread (SpeechRecognition)
└─────────┬─────────┘
          │ Signal Emitted
          ▼
┌───────────────────┐
│  VoiceEngine      │  ← STT: Google Speech API
│  (STT + TTS)      │  ← TTS: pyttsx3 (SAPI5, Windows native)
└─────────┬─────────┘
          │ command string
          ▼
┌───────────────────────────────────────────────┐
│             JarvisController                  │
│  (Main QThread — pattern-matched dispatcher)  │
│                                               │
│  ┌──────────────┐  ┌─────────────────────┐   │
│  │  AI Brain    │  │  Skill Modules       │   │
│  │  Ollama →    │  │  DesktopActions      │   │
│  │  Gemini FB   │  │  MediaController     │   │
│  └──────────────┘  │  VolumeController    │   │
│                    │  BrightnessCtrl      │   │
│                    │  CalendarManager     │   │
│                    │  GmailReader         │   │
│                    │  TimerManager        │   │
│                    │  ReminderManager     │   │
│                    │  BatteryMonitor      │   │
│                    │  FileSearcher        │   │
│                    │  WindowManager       │   │
│                    │  NewsReader          │   │
│                    │  WhatsAppMessenger   │   │
│                    │  CustomCommands      │   │
│                    └─────────────────────┘   │
└───────────────────────────────────────────────┘
          │
          ▼
┌───────────────────┐
│   PyQt5 HUD GUI   │  ← Iron Man-style; signals via pyqtSignal
└───────────────────┘
```

### Workflow — Voice Command Lifecycle
```
1. Passive Listen   → WakeWordListener monitors mic continuously
2. Wake Detection   → "Hey Jarvis [cmd]" or hotkey J
3. Activation       → GUI updates to LISTENING state
4. STT              → Google Speech API transcribes audio → string
5. Dispatch         → JarvisController.process_command() matches pattern
6. Execution        → Matched skill module executes action
   └─ No match?     → AIBrain.get_response() called (Ollama → Gemini)
7. TTS Response     → VoiceEngine.speak() with COM-initialized thread
8. GUI Update       → Console log, status badge updated via pyqtSignal
9. Reset            → WakeWordListener resumes
```

### Memory Architecture
```
memory/
├── user_data.json          # Name, preferences, session counters
├── app_paths.json          # App name → exe path mappings (22 apps)
├── reminders.json          # Persistent reminder queue
├── custom_commands.json    # User-defined trigger → action mappings
├── whatsapp_contacts.json  # Contact name → phone number
├── gmail_token.pickle      # Gmail OAuth2 refresh token
└── calendar_token.pickle   # Calendar OAuth2 refresh token
```

---

## 3. AI Integration

### Dual-Backend Architecture

```
get_response(prompt)
      │
      ├── ollama_available? ──YES──▶ _ask_ollama()
      │                                 │
      │                            ollama.chat(model='llama3.2')
      │                            runs purely LOCAL, 0 API cost
      │
      └── NO / Error ──────────▶ _ask_gemini()
                                      │
                               gemini-2.0-flash
                                      │
                               rate limit? → gemini-1.5-flash (fallback)
                                      │
                               429 / quota? → retry 3x with backoff
                                              (5s, 10s, 15s)
```

### Prompt Engineering
Every request is prefixed with a JARVIS persona system prompt:
```
You are JARVIS, a highly intelligent and sophisticated AI assistant.
You speak in a refined, professional manner with a touch of British wit.
Keep responses brief but informative — 1-3 sentences for simple queries.
```

The `_build_context()` method injects the last 6 conversation exchanges before each new query, giving the model short-term session memory without overflowing the context window.

### Latency Handling
| Scenario | Strategy |
|----------|----------|
| Ollama cold start | First query ~2-4s (model loads into VRAM/RAM), subsequent <1s |
| Gemini quota hit | Automatic fallback to `gemini-1.5-flash` |
| Gemini 429 error | Exponential backoff: 5s → 10s → 15s, then error message |
| Min request interval | 1.0s enforced between Gemini calls to avoid burst throttling |

---

## 4. Functional Capabilities

### Voice Activation
- **Engine:** `SpeechRecognition` library with Google Speech API backend
- **Energy Threshold:** 4000 (fixed, non-dynamic) to avoid noise triggers
- **Wake Phrases:** `["hey jarvis", "jarvis", "hey travis", "hey javis", ...]`
- **Hotkey:** `J` key via `pynput` keyboard listener (runs in parallel)
- **Inline Commands:** "Hey Jarvis battery status" → command extracted and dispatched in the same recognition cycle without a second listen

### Task Execution Map

| Category | Commands (Examples) |
|----------|---------------------|
| **System** | Shutdown, Restart, Sleep, Lock, Screenshot |
| **Apps** | "Open Chrome", "Close Notepad", "Open VS Code" |
| **Media** | "Play music", "Pause", "Next/Prev song", "Open Spotify" |
| **Volume** | "Volume up/down", "Set volume to 50", "Mute" |
| **Brightness** | "Brightness up/down", "Set brightness to 70" |
| **Windows** | "Minimize all", "Switch window", "Snap left/right" |
| **Web** | "Search AI news", "Open YouTube", "Search cats on YouTube" |
| **Files** | "Find report.pdf", "Open Downloads folder" |
| **Calculator** | "What is 25 times 4?" → parsed with `numexpr`-safe eval |
| **Clipboard** | "Copy", "Paste", "What's in my clipboard?" |
| **Timer** | "Set timer for 5 minutes" → `winsound.Beep` alarm on completion |
| **Reminders** | "Remind me in 10 minutes to drink water" → persisted to JSON |
| **News** | "Read the news" → Google News RSS parsed via `requests` |
| **Battery** | "Battery status" → `psutil.sensors_battery()` |
| **Gmail** | "Read my emails" → Gmail API, returns top 3 unread summaries |
| **Calendar** | "My schedule" → Google Calendar API, returns upcoming 3 events |
| **WhatsApp** | "Send WhatsApp to Mom saying I'm home" → opens WhatsApp Web |
| **Custom** | "When I say X do Y" → saved to `custom_commands.json` |
| **AI Chat** | Anything unmatched → routed to Ollama/Gemini |

### File Handling
- `FileSearcher` uses `os.walk()` to recursively search common user directories (`Desktop`, `Documents`, `Downloads`, `C:\`)
- Results sorted by modification time; top match auto-opened via `os.startfile()`

### System Automation
- `DesktopActions` uses `subprocess.Popen()` for app launching with path lookup from `app_paths.json`
- `WindowManager` uses `pyautogui` and `keyboard` for window snapping, switching, and virtual desktop control
- Shutdown/Restart/Sleep issued via `subprocess.run(["shutdown", ...])` or `ctypes.windll.PowrProf`

### Conversational Intelligence
- Last 6 exchanges injected as context into every AI prompt
- User name loaded from `memory/user_data.json` and personalized into responses
- Custom commands act as user-trainable macros that expand into full command chains

---

## 5. Technical Stack

### Languages
- **Python 3.10+** — entire codebase

### Core Libraries
| Library | Role |
|---------|------|
| `PyQt5` | Main GUI framework (HUD, signals, threads) |
| `pyttsx3` | Text-to-speech via Windows SAPI5 |
| `SpeechRecognition` | STT capture + Google transcription |
| `ollama` | Local LLM inference client |
| `google-generativeai` | Gemini API client |
| `psutil` | CPU, RAM, battery monitoring |
| `pycaw` + `comtypes` | Windows audio session API (volume) |
| `screen-brightness-control` | WMI-based display brightness control |
| `pyautogui` | Mouse/keyboard simulation |
| `pynput` | Global keyboard hotkey listener |
| `pyperclip` | Cross-process clipboard access |
| `pythoncom` / `pywin32` | COM initialization for TTS in threads |
| `requests` | HTTP calls (News RSS, web APIs) |

### Google APIs
| API | Auth Method | Scope |
|-----|-------------|-------|
| Gmail API | OAuth2 (`google-auth-oauthlib`) | `gmail.readonly` |
| Google Calendar API | OAuth2 | `calendar.readonly`, `calendar.events` |
| Gemini API | API Key | `generativelanguage.googleapis.com` |
| Google Speech-to-Text | API Key (via SpeechRecognition) | Audio transcription |

---

## 6. Performance

### Response path

Latency has not been benchmarked, so this section describes the path rather than quoting numbers.

- **Keyword commands** (open an app or folder, time and date, volume, timers, reminders, screenshots, clipboard) are matched in `process_command` and run locally with no model call.
- **Everything else** goes to `AIBrain.get_response`: Ollama (`llama3.2` by default) when it is running, otherwise Gemini, with up to 3 retries.
- The last 6 turns are sent as context.

### Offline vs Online
| Feature | Offline | Online |
|---------|---------|--------|
| AI Chat | ✅ Ollama | ✅ Gemini fallback |
| Voice STT | ❌ (Google Speech API) | ✅ |
| Gmail / Calendar | ❌ | ✅ |
| News | ❌ | ✅ |
| System automation | ✅ | ✅ |
| All other commands | ✅ | ✅ |

### Memory Storage
- **Session context:** In-memory Python list (last 6 turns)
- **Persistent data:** JSON files in `memory/` directory
- **Auth tokens:** Pickle-serialized OAuth2 tokens (auto-refreshed)

---

## 7. Security

### API Key Handling
- All API keys stored in `config.ini` — **never hardcoded**
- `config.ini` should be added to `.gitignore` before pushing to any repository
- Gemini key loaded at runtime via `configparser`
- A safe `config.example.ini` template is provided for onboarding

### Authentication Logic
```
Gmail / Calendar OAuth2 Flow:
  1. credentials.json loaded from memory/
  2. Token checked for existence + validity (token.pickle)
  3. If expired → auto-refresh via google-auth
  4. If no token → browser-based OAuth2 consent flow
  5. Token saved back to pickle for future sessions
```
- Uses **read-only scopes** for both Gmail and Calendar by default
- No user passwords are stored anywhere; OAuth2 tokens are Google-managed

---

## 8. Future Improvements

| Feature | Description |
|---------|-------------|
| **Offline STT** | Integrate `Whisper` (OpenAI) for fully offline speech recognition |
| **Face Auth** | Re-enable `face_recognition` for biometric login |
| **Voice Auth** | Re-enable `resemblyzer` for voice-print verification |
| **RAG Memory** | Long-term episodic memory using ChromaDB + embeddings |
| **Plugin System** | Hot-loadable skill modules so users can add features without editing source |
| **Multi-modal** | Integrate screen capture + vision LLM (e.g., LLaVA) for "what's on my screen?" |
| **Cross-device Sync** | Sync reminders & custom commands across devices via Firebase |
| **Home Automation** | MQTT/Home Assistant integration for smart home control |
| **Spotify API** | Full Spotify Web API integration for track search & playlist control |
| **Wakeword Model** | Train a custom lightweight wakeword model (Porcupine/Precise) to eliminate Google STT dependency for activation |

---

<div align="center">
  Built with Python 3.10+ • PyQt5 • Ollama • Google Gemini
</div>
