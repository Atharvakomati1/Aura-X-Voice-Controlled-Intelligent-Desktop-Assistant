from datetime import datetime
import os
import re
import subprocess
import time
from urllib.parse import quote_plus
import webbrowser

from dotenv import load_dotenv

from core.app_control import open_app
from services.ai_service import ask_ai

load_dotenv()

last_opened_app = None
awaiting_song = False
_spotify_api_disabled = False

# ── Spotify credentials ───────────────────────────────────────────────────────
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")

_ACTION_PREFIXES = (
    "open ",
    "close ",
    "search ",
    "play ",
    "find ",
    "google ",
    "youtube ",
    "what time",
    "what's the time",
    "whats the time",
    "tell me the time",
)


def is_detailed_request(command):
    keywords = ["explain", "detail", "in depth", "deep"]
    return any(word in command.lower() for word in keywords)


def _should_split_multi_command(command: str) -> bool:
    if " and " not in command:
        return False
    parts = [p.strip() for p in command.split(" and ") if p.strip()]
    if len(parts) < 2:
        return False
    # Only split when every part looks like an actual command (not prose like "explain bread and butter")
    return all(part.startswith(_ACTION_PREFIXES) or part == "time" for part in parts)


def _clean_search_query(command: str, platform: str | None) -> str:
    query = re.sub(r"\bsearch\b", "", command, count=1, flags=re.IGNORECASE)
    if platform:
        query = re.sub(rf"\b(?:on|in|for)\s+{platform}\b", "", query, flags=re.IGNORECASE)
        query = re.sub(rf"\b{platform}\b", "", query, flags=re.IGNORECASE)
    query = re.sub(r"^\s*for\s+", "", query, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", query).strip()


def handle_search(command):
    global last_opened_app
    command = command.lower().strip()

    if not re.search(r"\bsearch\b", command):
        return None

    platform = None
    if re.search(r"\byoutube\b", command):
        platform = "youtube"
    elif re.search(r"\bgoogle\b", command):
        platform = "google"

    query = _clean_search_query(command, platform)
    if not query:
        return None

    encoded = quote_plus(query)

    if platform == "youtube":
        webbrowser.open(f"https://www.youtube.com/results?search_query={encoded}")
        last_opened_app = "youtube"
        return f"Searching YouTube for {query}"

    if platform == "google":
        webbrowser.open(f"https://www.google.com/search?q={encoded}")
        last_opened_app = "google"
        return f"Searching Google for {query}"

    if last_opened_app == "youtube":
        webbrowser.open(f"https://www.youtube.com/results?search_query={encoded}")
        return f"Searching YouTube for {query}"

    webbrowser.open(f"https://www.google.com/search?q={encoded}")
    return f"Searching Google for {query}"


def _get_track_uri(song: str) -> str | None:
    """
    Uses Spotify's Search API to find the exact track URI for a song name.
    Returns e.g. "spotify:track:6rqhFgbbKwnb9MLmUQDhG6" or None on failure.
    Note: Spotify requires an active Premium subscription on the app owner's
    account for Web API search; if a 403 is returned we stop retrying this session.
    """
    global _spotify_api_disabled

    if _spotify_api_disabled:
        return None
    if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET:
        _spotify_api_disabled = True
        print("[Spotify Search] Missing credentials; using desktop search URI fallback.")
        return None

    try:
        import spotipy
        from spotipy.oauth2 import SpotifyClientCredentials

        sp = spotipy.Spotify(
            auth_manager=SpotifyClientCredentials(
                client_id=SPOTIFY_CLIENT_ID,
                client_secret=SPOTIFY_CLIENT_SECRET,
            )
        )
        results = sp.search(q=song, type="track", limit=1)
        tracks = results.get("tracks", {}).get("items", [])
        if tracks:
            return tracks[0]["uri"]
    except Exception as e:
        if "403" in str(e) or "401" in str(e):
            _spotify_api_disabled = True
            print(f"[Spotify Search] API unavailable ({e}); using search URI fallback for this session.")
        else:
            print(f"[Spotify Search] {e}")
    return None


def _ensure_spotify_running() -> bool:
    """Launches Spotify desktop app if not already running."""
    spotify_paths = [
        os.path.expandvars(r"%APPDATA%\Spotify\Spotify.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WindowsApps\Spotify.exe"),
        r"C:\Program Files\Spotify\Spotify.exe",
    ]
    for path in spotify_paths:
        if os.path.exists(path):
            try:
                subprocess.Popen([path])
                return True
            except Exception:
                pass
    try:
        os.system("start spotify")
        return True
    except Exception:
        return False


def _is_spotify_running() -> bool:
    try:
        result = subprocess.run(
            ["tasklist", "/fi", "imagename eq Spotify.exe"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return "Spotify.exe" in result.stdout
    except Exception:
        return False


def open_spotify_and_play(song: str) -> str:
    """Opens Spotify and plays a track URI, or falls back to Spotify search."""
    song = song.strip()

    if not song:
        _ensure_spotify_running()
        return "Opening Spotify"

    print(f"[Spotify] Looking up track: {song}")
    track_uri = _get_track_uri(song)

    if track_uri:
        uri = track_uri
        msg = f"Playing '{song}' on Spotify"
        print(f"[Spotify] Found URI: {uri}")
    else:
        uri = "spotify:search:" + quote_plus(song).replace("+", "%20")
        msg = f"Searching '{song}' on Spotify"
        print("[Spotify] Using search URI fallback")

    if not _is_spotify_running():
        _ensure_spotify_running()
        time.sleep(2.0)

    try:
        webbrowser.open(uri)
        return msg
    except Exception as e:
        return f"Spotify opened but couldn't play '{song}'. Error: {e}"


def _is_explicit_command(command: str) -> bool:
    is_time_cmd = bool(
        re.search(r"\btime\b", command)
        and ("what" in command or "tell" in command or "current" in command or command == "time")
    )
    return (
        command.startswith(_ACTION_PREFIXES)
        or is_time_cmd
        or command in ("cancel", "stop", "never mind", "nevermind")
    )


def process_command(command):
    global awaiting_song, last_opened_app
    command = command.strip().lower()
    if not command:
        return "I didn't catch that. Please try again."

    # ── MULTI-COMMAND SPLIT ──────────────────────────────────
    if _should_split_multi_command(command):
        parts = [p.strip() for p in command.split(" and ") if p.strip()]
        responses = []
        for part in parts:
            result = process_command(part)
            if result:
                responses.append(result)
        return ". ".join(responses)

    # ── PENDING SONG PROMPT ──────────────────────────────────
    if awaiting_song:
        if command in ("cancel", "stop", "never mind", "nevermind", "no"):
            awaiting_song = False
            return "Okay, cancelled song request."
        if not _is_explicit_command(command):
            awaiting_song = False
            return open_spotify_and_play(command)
        # User issued a real command instead of a song name — clear state and proceed
        awaiting_song = False

    # ── SEARCH ───────────────────────────────────────────────
    search_result = handle_search(command)
    if search_result:
        return search_result

    # ── OPEN WEBSITES ────────────────────────────────────────
    if "open youtube" in command:
        webbrowser.open("https://youtube.com")
        last_opened_app = "youtube"
        return "Opening YouTube"

    if "open google" in command:
        webbrowser.open("https://google.com")
        last_opened_app = "google"
        return "Opening Google"

    if "open github" in command:
        webbrowser.open("https://github.com")
        return "Opening GitHub"

    # ── MUSIC ────────────────────────────────────────────────
    if "play song" in command or "play music" in command:
        awaiting_song = True
        return "Which song would you like to play?"

    if command.startswith("play "):
        song = command.replace("play ", "", 1).strip()
        if song:
            return open_spotify_and_play(song)

    # ── OPEN / CLOSE SPOTIFY ─────────────────────────────────
    if "open spotify" in command:
        return open_spotify_and_play("")

    if "close spotify" in command:
        subprocess.run(["taskkill", "/f", "/im", "Spotify.exe"], capture_output=True)
        return "Closing Spotify"

    # ── OPEN APPS ────────────────────────────────────────────
    if "open chrome" in command:
        os.system("start chrome")
        return "Opening Chrome"

    if "open notepad" in command:
        subprocess.Popen(["notepad.exe"])
        return "Opening Notepad"

    if "open calculator" in command:
        subprocess.Popen(["calc.exe"])
        return "Opening Calculator"

    if "open vs code" in command or "open vscode" in command:
        subprocess.Popen("code", shell=True)
        return "Opening Visual Studio Code"

    # ── CLOSE APPS ───────────────────────────────────────────
    if "close chrome" in command:
        subprocess.run(["taskkill", "/f", "/im", "chrome.exe"], capture_output=True)
        return "Closing Chrome"

    if "close notepad" in command:
        subprocess.run(["taskkill", "/f", "/im", "notepad.exe"], capture_output=True)
        return "Closing Notepad"

    if "close vs code" in command or "close vscode" in command:
        subprocess.run(["taskkill", "/f", "/im", "Code.exe"], capture_output=True)
        return "Closing VS Code"

    # ── TIME ─────────────────────────────────────────────────
    if re.search(r"\btime\b", command) and (
        "what" in command or "tell" in command or "current" in command or command == "time"
    ):
        return f"It's {datetime.now().strftime('%I:%M %p')}"

    # ── DYNAMIC APP OPEN ─────────────────────────────────────
    if command.startswith("open "):
        app_name = command.replace("open ", "", 1).strip()
        result = open_app(app_name)
        if result:
            return result

    # ── AI FALLBACK ──────────────────────────────────────────
    if is_detailed_request(command):
        return ask_ai(command + " Give a detailed explanation.")
    return ask_ai(command)
