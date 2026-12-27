"""
text_to_speech.py  —  AURA-X Voice Engine
Uses Microsoft Edge TTS (neural voices, free, no API key needed).
Falls back to pyttsx3 if offline or Edge TTS fails.

Install dependency:  pip install edge-tts
"""

import asyncio
import os
import re
import tempfile
import threading


# ── Voice config ──────────────────────────────────────────────────────────────
# Best Jarvis-like voices to try:
#   "en-US-GuyNeural"        — deep, calm, professional (closest to Jarvis)
#   "en-US-ChristopherNeural"— authoritative, smooth
#   "en-US-EricNeural"       — clear, neutral
#   "en-GB-RyanNeural"       — British, sharp (very Jarvis-esque)
#   "en-GB-ThomasNeural"     — British, composed

VOICE = "en-US-ChristopherNeural"
RATE = "+8%"
PITCH = "-5Hz"
VOLUME = "+0%"

# Serialize audio mixer usage so overlapping calls cannot corrupt pygame state
_audio_lock = threading.Lock()


# ── Text pre-processing ───────────────────────────────────────────────────────

def _preprocess(text: str) -> str:
    """Clean markdown, expand abbreviations, and add natural pauses for TTS."""
    text = re.sub(r"\*{1,2}(.*?)\*{1,2}", r"\1", text)
    text = re.sub(r"_{1,2}(.*?)_{1,2}", r"\1", text)
    text = re.sub(r"```.*?```", "code block omitted", text, flags=re.DOTALL)
    text = re.sub(r"`(.*?)`", r"\1", text)

    replacements = {
        r"\bAI\b": "A.I.",
        r"\bAPI\b": "A.P.I.",
        r"\bURL\b": "U.R.L.",
        r"\bUI\b": "U.I.",
        r"\bOS\b": "O.S.",
        r"\be\.g\.\b": "for example",
        r"\bi\.e\.\b": "that is",
        r"\betc\.\b": "et cetera",
        r"\bvs\.\b": "versus",
        r"\bDr\.\b": "Doctor",
        r"\bMr\.\b": "Mister",
        r"\bMs\.\b": "Miss",
    }
    for pattern, replacement in replacements.items():
        text = re.sub(pattern, replacement, text)

    text = text.replace("...", ", ")
    text = text.replace(" - ", ", ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


# ── Core async TTS ───────────────────────────────────────────────────────────

async def _speak_edge(text: str, stop_event: threading.Event | None = None):
    import edge_tts
    import pygame

    text = _preprocess(text)
    if not text or (stop_event and stop_event.is_set()):
        return

    tmp_path = None
    mixer_initialized = False
    try:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        tmp_path = tmp.name
        tmp.close()

        communicate = edge_tts.Communicate(
            text,
            voice=VOICE,
            rate=RATE,
            pitch=PITCH,
            volume=VOLUME,
        )
        await communicate.save(tmp_path)

        if stop_event and stop_event.is_set():
            return

        with _audio_lock:
            pygame.mixer.init()
            mixer_initialized = True
            pygame.mixer.music.load(tmp_path)
            pygame.mixer.music.play()

            while pygame.mixer.music.get_busy():
                if stop_event and stop_event.is_set():
                    pygame.mixer.music.stop()
                    break
                await asyncio.sleep(0.05)

            pygame.mixer.music.stop()
            pygame.mixer.quit()
            mixer_initialized = False
    finally:
        if mixer_initialized:
            try:
                pygame.mixer.music.stop()
                pygame.mixer.quit()
            except Exception:
                pass
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


# ── Fallback: pyttsx3 ────────────────────────────────────────────────────────

def _speak_fallback(text: str, stop_event: threading.Event | None = None):
    """pyttsx3 fallback if Edge TTS is unavailable (offline)."""
    if stop_event and stop_event.is_set():
        return
    import pyttsx3

    text = _preprocess(text)
    if not text:
        return

    with _audio_lock:
        engine = pyttsx3.init()
        try:
            engine.setProperty("rate", 165)
            engine.setProperty("volume", 1.0)
            voices = engine.getProperty("voices")
            # Prefer a male SAPI voice (index 0) to match en-US-ChristopherNeural
            if voices:
                engine.setProperty("voice", voices[0].id)
            engine.say(text)
            engine.runAndWait()
        finally:
            try:
                engine.stop()
            except Exception:
                pass


# ── Public API ────────────────────────────────────────────────────────────────

def speak(text: str, stop_event: threading.Event | None = None):
    """
    Speak text using Edge TTS neural voice.
    Automatically falls back to pyttsx3 if Edge TTS fails.
    Pass a threading.Event as stop_event to allow cooperative cancellation.
    """
    if not text or not text.strip():
        return
    if stop_event and stop_event.is_set():
        return

    try:
        asyncio.run(_speak_edge(text, stop_event=stop_event))
    except Exception as e:
        if stop_event and stop_event.is_set():
            return
        print(f"[TTS] Edge TTS failed ({e}), using fallback.")
        _speak_fallback(text, stop_event=stop_event)
