"""Settings for the retro console. Configure by editing this file."""

import os
from pathlib import Path

# Screen dimensions
SCREEN_WIDTH = 80
SCREEN_HEIGHT = 24

# Game settings
MAX_GAME_DURATION = None  # Set to number of seconds, or None for no limit
GAMES_DIR = Path("games")

# High score settings
FORBIDDEN_WORDS_FILE = Path(__file__).parent / "banned_words.txt"

# Timeout settings
GAME_SELECT_TIMEOUT = 60  # Seconds of inactivity before returning to splash

# Database settings
DATABASE_PATH = Path("retro_console.db")

# Logging
LOG_FILE = Path("retro_console.log")

# Sound settings
# Path to a SoundFont (.sf2) file for FluidSynth.
# Auto-detected from known install locations; set explicitly to override.
def _find_soundfont() -> Path | None:
    candidates = [
        Path("/usr/share/sounds/sf2/FluidR3_GM.sf2"),                               # Debian/Ubuntu
        Path("/opt/homebrew/share/fluid-synth/sf2/VintageDreamsWaves-v2.sf2"),      # macOS Homebrew (Apple Silicon)
        Path("/usr/local/share/fluid-synth/sf2/VintageDreamsWaves-v2.sf2"),         # macOS Homebrew (Intel)
        Path("/usr/share/sounds/sf2/default.sf2"),                                   # Some Linux distros
    ]
    for p in candidates:
        if p.exists():
            return p
    return None

SOUNDFONT: Path | None = _find_soundfont()

# FluidSynth audio driver. Auto-detected from running audio system.
# Set explicitly to override (e.g. "alsa", "pulseaudio", "pipewire").
def _find_audio_driver() -> str | None:
    uid = os.getuid()
    if Path(f"/run/user/{uid}/pipewire-0").exists():
        return "pipewire"
    if Path(f"/run/user/{uid}/pulse").exists():
        return "pulseaudio"
    return None

FLUIDSYNTH_AUDIO_DRIVER: str | None = _find_audio_driver()

# Directories to search (in order) for MIDI sound files.
# Each entry is a Path to a directory containing .mid or .midi files.
SOUNDS_DIRS: list[Path] = [Path("sounds")]

# Key mapping: logical button names to keyboard key names
# Joystick 1 (player 1): directions arrive as WASD characters.
KEY_MAPPING = {
    # Joystick directions
    "UP": "w",
    "LEFT": "a",
    "DOWN": "s",
    "RIGHT": "d",
    # Action buttons
    "A": "z",
    "B": "x",
    "C": "c",
    "D": "v",
    "H": "f",
}

# Joystick 2 (player 2, used by two-player games like Tron): directions
# arrive as numeric keypad characters.
P2_KEY_MAPPING = {
    "UP": "8",
    "LEFT": "4",
    "DOWN": "2",
    "RIGHT": "6",
}

# Reverse mapping for quick lookup
_KEY_TO_LOGICAL = {v: k for k, v in KEY_MAPPING.items()}


def get_logical_key(key_name):
    """Convert a keyboard key name to a logical button name."""
    return _KEY_TO_LOGICAL.get(key_name)


def get_forbidden_words():
    """Load forbidden words from file if specified."""
    if FORBIDDEN_WORDS_FILE is None:
        return set()

    path = Path(FORBIDDEN_WORDS_FILE)
    if not path.exists():
        return set()

    words = set()
    with open(path, "r") as f:
        for line in f:
            word = line.strip().upper()
            if word and not word.startswith("#") and len(word) == 3:
                words.add(word)
    return words
