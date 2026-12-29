"""All settings in one place. Secrets come from the .env file."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # lets the pure-logic modules run without extra packages
    def load_dotenv(*_args, **_kwargs):
        return False

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
PATIENT_DIR = DATA_DIR / "patients"
RECORDING_DIR = DATA_DIR / "recordings"
VOICE_DIR = DATA_DIR / "voice"
DB_PATH = DATA_DIR / "blinktalk.db"
FACE_MODEL = ROOT / "models" / "face_landmarker.task"
BLINK_MODEL = ROOT / "models" / "blink_model.joblib"
NATURAL_BLINKS_CSV = DATA_DIR / "public" / "natural_blinks.csv"

# --- Blink timing (seconds) ---
DELIBERATE_MIN_S = 0.7    # shortest closure that counts as deliberate (rule)
REST_S = 3.0              # longer than this means the patient is resting

# --- Head movement ---
HEAD_TURN_LIMIT = 0.12    # nose offset / face width, away from the neutral pose
HEAD_ROLL_LIMIT = 15.0    # degrees away from the neutral pose
HEAD_HOLD_S = 1.0         # how long the movement must be held

# --- Board ---
SCAN_STEP_S = 1.5
CONFIRM_WINDOW_S = 5.0
MAX_PICKS = 3

# --- Alerts ---
ALERT_REPEAT_S = 60.0


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()
