---
name: aura-x-assistant
description: >-
  Set up, configure, run, customize, and troubleshoot the AURA-X Windows
  voice-controlled AI desktop assistant (PyQt6 HUD, OpenRouter AI chat with
  local memory, Edge TTS / pyttsx3 voice output, Google Speech Recognition,
  OpenWeatherMap greeting, Spotify search/playback, and Windows app control).
  Use whenever a user asks to install, launch, modify, add commands to, change
  the voice or AI model of, or debug AURA-X.
---

# AURA-X Desktop Assistant Skill

Guide for setting up, operating, customizing, and maintaining **AURA-X** on Windows 10/11.

---

## 1. Architecture Map

Only these files power the live application:

- `main.py` — Entry point; calls `gui.qt_app.run_app()`.
- `gui/qt_app.py` — PyQt6 interface (`AuraApp`, `NeuralOrb`, `ChatDisplay`, `StreamingResponseEngine`) and background `QThread` workers (`GreetingWorker`, `VoiceWorker`, `AIWorker`, `SentenceSpeaker`).
- `core/brain.py` — Command routing (`process_command`), search (`handle_search`), multi-command splitting, Spotify lookup/fallback (`open_spotify_and_play`), app open/close, and AI fallback.
- `core/app_control.py` — Windows Start Menu `.lnk` scanner (`find_app`) and launcher (`open_app` via `os.startfile`).
- `services/ai_service.py` — OpenRouter HTTP client (`ask_ai`) and rolling conversation memory persisted in `memory.json`.
- `services/greeting_service.py` — Time-of-day greeting, date wording, IP geolocation (`ip-api.com`), and OpenWeatherMap lookup.
- `services/speech_to_text.py` — Microphone capture and Google Speech Recognition (`listen`).
- `services/text_to_speech.py` — Microsoft Edge TTS neural voice (`speak`) with cooperative `stop_event` cancellation and `pyttsx3` offline fallback.
- `.env.example` — Template for required/optional environment variables.
- `requirements.txt` — UTF-8 Python dependency list.

Unused legacy files (do not route new features through these): `gui/app.py`, `core/intents.py`, `config.py`, `data/chat_history.json`.

---

## 2. Environment Setup (Windows 10/11)

1. Confirm OS is Windows 10/11 and Python is **3.10+**.
2. Create and activate a virtual environment in the project root:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
   If script execution is blocked, instruct the user to run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once.
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
   If `PyAudio` fails to build from source, use a prebuilt wheel matching the Python version on Windows (or `pip install pipwin; pipwin install pyaudio`).
4. Create `.env` from `.env.example` (never overwrite an existing `.env` and never print secret values):
   ```powershell
   if (-not (Test-Path .env)) { Copy-Item .env.example .env }
   ```
   Required/optional keys:
   - `OPENROUTER_API_KEY` *(required for AI chat)* — https://openrouter.ai/
   - `WEATHER_API_KEY` *(optional, startup greeting weather)* — https://openweathermap.org/api
   - `SPOTIFY_CLIENT_ID` & `SPOTIFY_CLIENT_SECRET` *(optional; Web API track search requires Spotify Premium on the app owner's account)* — https://developer.spotify.com/dashboard
5. Launch the app:
   ```powershell
   python main.py
   ```

---

## 3. Common Customizations

### Change the Voice
Edit the constants at the top of `services/text_to_speech.py`:
- `VOICE` (e.g., `"en-US-ChristopherNeural"`, `"en-US-GuyNeural"`, `"en-GB-RyanNeural"`, `"en-GB-ThomasNeural"`)
- `RATE` (e.g., `"+8%"`), `PITCH` (e.g., `"-5Hz"`), `VOLUME` (e.g., `"+0%"`)

### Change the AI Model, Personality, or Memory Window
Edit `services/ai_service.py`:
- `SYSTEM_PROMPT` — Controls AURA-X's tone and behavior.
- `MAX_MEMORY_MESSAGES` — Number of recent `user`/`assistant` turns kept (default `8`).
- `data["model"]` — Currently `"openrouter/auto"`; swap to any valid OpenRouter model ID.
- `data["max_tokens"]` — Currently `500`.

Always preserve the slice pattern `[SYSTEM_PROMPT] + history_tail[-MAX_MEMORY_MESSAGES:]` so the system prompt is never duplicated into `memory.json`.

### Add a New Desktop Command
Edit `process_command()` in `core/brain.py`:
1. Add a clear branch **before** the dynamic `open ` fallback and AI fallback.
2. Launch GUI apps non-blockingly with `subprocess.Popen([...])` or `os.startfile(...)` (never blocking `os.system("notepad")` style calls).
3. Use `subprocess.run(["taskkill", "/f", "/im", "<exe>"], capture_output=True)` for closing apps.
4. If the command uses a new starting verb, add it to `_ACTION_PREFIXES` so chained `" and "` splitting and `awaiting_song` escape logic recognize it.
5. Keep search URLs URL-encoded with `urllib.parse.quote_plus`.

### Reset Memory
Delete `memory.json` (recreated automatically on the next successful AI reply).

---

## 4. Safety & Concurrency Rules (When Editing Code)

- **Never use `QThread.terminate()`** in `gui/qt_app.py`. Use the existing cooperative `threading.Event` (`stop_event`) passed to `services.text_to_speech.speak()`.
- **Keep HTML escaped** in `ChatDisplay.append_user()` / `append_system()` via `html.escape()`.
- **Use `QLabel("AURA\u2011X")`** rather than HTML entities in `QLabel` auto-text mode (otherwise Qt renders `&#8209;` literally).
- **Do not block the GUI thread** with network/audio calls; run them inside `QThread` workers (`GreetingWorker`, `VoiceWorker`, `AIWorker`, `SentenceSpeaker`).
- **Keep secrets untracked**: Never commit `.env`, `.cache`, or `memory.json`. Check `git status` before creating commits or distribution archives.
- **Avoid polluting `chat_history`** on failed API calls; only append user + assistant messages after a valid response is returned.

---

## 5. Verification Checklist After Changes

Run these quick checks from the project root:

```powershell
# 1. Syntax check
.\venv\Scripts\python.exe -m py_compile main.py core\app_control.py core\brain.py services\ai_service.py services\greeting_service.py services\speech_to_text.py services\text_to_speech.py gui\qt_app.py

# 2. Dependency integrity
.\venv\Scripts\python.exe -m pip check

# 3. Clean import test
.\venv\Scripts\python.exe -c "import core.brain, core.app_control, services.ai_service, services.greeting_service, services.speech_to_text, services.text_to_speech, gui.qt_app; print('IMPORTS OK')"
```

For UI verification without opening a window, run with `QT_QPA_PLATFORM=offscreen`.

---

## 6. Troubleshooting

| Symptom | Cause & Fix |
| --- | --- |
| `OPENROUTER_API_KEY is not configured in .env.` | Ensure `.env` exists next to `main.py` and contains a valid key. |
| `Weather is currently unavailable` | Check `WEATHER_API_KEY` in `.env` and internet access. Note: free `ip-api.com` geolocation uses HTTP. |
| Spotify falls back to desktop search (`403`) | Spotify Web API `/v1/search` requires an active Premium subscription on the app owner's account. AURA-X automatically disables retries for the session and opens `spotify:search:`. |
| `No voice input detected` or mic error | Verify Windows microphone permission for Python/terminal, default input device, and `PyAudio` installation. |
| Robotic fallback voice | Edge TTS could not reach Microsoft's endpoint (check internet/firewall); AURA-X automatically falls back to offline `pyttsx3`. |
| `QThread` crash on exit | Ensure `closeEvent` signals `stop_event` and waits for active workers (`GreetingWorker`, `AIWorker`, `VoiceWorker`, `SentenceSpeaker`). |
