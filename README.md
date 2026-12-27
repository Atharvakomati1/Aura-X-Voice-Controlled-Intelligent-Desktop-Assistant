# AURA-X — Voice-Controlled AI Desktop Assistant

AURA-X is a futuristic desktop AI assistant built with Python and PyQt6. It combines neural text-to-speech, speech recognition, LLM chat with persistent memory, live weather greetings, web/YouTube search, Spotify integration, and Windows app control inside a sci-fi terminal interface.

---

## Features

- **Modern PyQt6 HUD**: Animated neural orb, waveform status strip, live clock/uptime tracker, activity log, and sentence-synced typing + voice playback.
- **Voice & Text Interaction**: Speak via microphone (Google Speech Recognition) or type commands directly. Includes cooperative **Stop** and **Clear Chat** controls.
- **AI Chat with Memory**: Powered by OpenRouter (`openrouter/auto`) with rolling short-term conversation memory stored locally in `memory.json`.
- **Natural Neural Voice**: Uses Microsoft Edge TTS (`edge-tts`, no API key required) with automatic offline fallback to `pyttsx3`.
- **Startup Greeting**: Time-of-day greeting, formatted date, and optional live weather based on IP geolocation (OpenWeatherMap).
- **Desktop Automation (Windows)**: Open/close common apps, dynamically launch installed apps from Start Menu shortcuts (`.lnk`), check the time, and run chained commands.
- **Web & Music Control**: Search Google/YouTube directly from voice or text, and launch/search songs in the Spotify desktop app.

---

## Requirements

- **OS**: Windows 10 or Windows 11 *(uses Windows-specific app launching, Start Menu shortcuts, and `tasklist`/`taskkill`)*
- **Python**: 3.10 or higher
- **Microphone & Internet Connection**: Required for voice input, AI responses, Edge TTS, and weather. *(Offline fallback is included for TTS via `pyttsx3`.)*
- **API Keys**:
  - **OpenRouter API Key** *(required for AI chat)* — https://openrouter.ai/
  - **OpenWeatherMap API Key** *(optional, for startup weather)* — https://openweathermap.org/api
  - **Spotify Client ID & Secret** *(optional, requires an active Spotify Premium subscription on the app owner's account for Web API search; otherwise falls back to opening Spotify desktop search)* — https://developer.spotify.com/dashboard

---

## Quick Start (Windows)

### 1. Extract the Project
Extract the ZIP archive to a folder on your PC (e.g., `C:\aura-x`).

### 2. Create a Virtual Environment
Open PowerShell inside the project folder and run:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

*(If PowerShell blocks script execution, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once and retry.)*

### 3. Install Dependencies

```powershell
pip install -r requirements.txt
```

> **Tip (PyAudio):** If `PyAudio` fails to install via `pip`, make sure you are using Python 3.10–3.12 on Windows or install it with `pip install pipwin` followed by `pipwin install pyaudio` / a prebuilt wheel matching your Python version.

### 4. Configure Environment Variables
Copy `.env.example` to `.env` and add your API keys:

```powershell
Copy-Item .env.example .env
```

Edit `.env`:

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
WEATHER_API_KEY=your_openweathermap_api_key_here
SPOTIFY_CLIENT_ID=your_spotify_client_id_here
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret_here
```

*(Never share or commit your `.env` file.)*

### 5. Run AURA-X

```powershell
python main.py
```

---

## Voice & Text Commands

| Category | Example Commands |
| --- | --- |
| **Web** | `open youtube`, `open google`, `open github` |
| **Search** | `search python tutorials`, `search youtube lo-fi beats`, `search google weather` |
| **Music** | `open spotify`, `close spotify`, `play <song name>`, `play music` (then say song name or `cancel`) |
| **Apps** | `open chrome`, `open notepad`, `open calculator`, `open vscode`, `open <installed app name>` |
| **Close Apps** | `close chrome`, `close notepad`, `close vscode`, `close spotify` |
| **Time** | `what time is it`, `tell me the time`, `current time` |
| **Chained** | `open youtube and search coding music` |
| **AI Chat** | Ask any question naturally (e.g., `explain quantum computing in detail`) |
| **Exit (Voice)** | `shutdown aura`, `exit aura`, `close yourself`, `quit aura` |

---

## Project Structure

```text
.
├── main.py                       # Entry point (launches PyQt6 app)
├── requirements.txt              # Python dependencies (UTF-8)
├── .env.example                  # Environment variable template
├── core/
│   ├── brain.py                  # Command routing, search, Spotify & AI fallback
│   ├── app_control.py            # Windows Start Menu (.lnk) app finder/launcher
│   └── intents.py                # Basic intent helper (unused in main UI)
├── gui/
│   ├── qt_app.py                 # Main PyQt6 interface & streaming TTS engine
│   └── app.py                    # Legacy Tkinter UI (unused)
└── services/
    ├── ai_service.py             # OpenRouter API client & rolling memory.json
    ├── greeting_service.py       # Greeting, date formatting, and weather lookup
    ├── speech_to_text.py         # Microphone input via SpeechRecognition
    └── text_to_speech.py         # Edge TTS neural voice + pyttsx3 fallback
```

---

## Customization

- **Change the Voice**: Edit `VOICE`, `RATE`, `PITCH`, and `VOLUME` at the top of `services/text_to_speech.py`.
  - Good options include `en-US-ChristopherNeural`, `en-US-GuyNeural`, `en-GB-RyanNeural`, and `en-GB-ThomasNeural`.
- **Change the AI Model / Personality**: Edit `model` (`openrouter/auto`) and `SYSTEM_PROMPT` in `services/ai_service.py`.
- **Clear Saved Conversation Memory**: Delete `memory.json` (it will be recreated automatically on the next AI reply).

---

## Troubleshooting

- **`API Error: OPENROUTER_API_KEY is not configured in .env.`**
  Make sure `.env` exists in the same folder as `main.py` and contains a valid `OPENROUTER_API_KEY`.
- **Weather says `"Weather is currently unavailable"`**
  Verify `WEATHER_API_KEY` is set in `.env` and active on OpenWeatherMap (new keys can take a few minutes to activate).
- **Spotify opens search instead of playing a track directly**
  Spotify's Web API search requires an active Premium subscription on the app owner's account. Without it, AURA-X automatically falls back to `spotify:search:` in the Spotify desktop app.
- **No voice input detected / microphone errors**
  Confirm Windows has granted microphone permission to your terminal/Python, your default input device is working, and `PyAudio` is installed.
- **Edge TTS fails or falls back to robotic voice**
  Check your internet connection. If Edge TTS cannot reach Microsoft's endpoint, AURA-X automatically falls back to the offline `pyttsx3` voice.

---

## Notes

- Conversation history is stored locally in `memory.json` (generated at runtime; not included in the repository).
- Geolocation for weather uses `ip-api.com` (HTTP on the free tier) to detect your city.
- Voice recognition sends captured audio snippets to Google's speech recognition API via the `SpeechRecognition` package.
