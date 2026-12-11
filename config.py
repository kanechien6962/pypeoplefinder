"""PyFinder - Configuration & Constants"""
import os
from pathlib import Path

APP_NAME = "PeopleFinder"
APP_FOLDER = "pyFinder"
APP_DATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP_FOLDER
# Writable runtime data lives in LocalAppData. The bundled resource file is used
# as a read-only initial dataset/fallback (also works with PyInstaller --onefile).
RESOURCE_DIR = Path(__file__).resolve().parent / "resources"
CONTACTS_RESOURCE = RESOURCE_DIR / "contacts.json.enc"
CONTACTS_ENC = APP_DATA_DIR / "contacts.json.enc"

# encryption key
XOR_KEY = b"42581937"

# Search configuration
SEARCH_FIELDS = ["Name", "Email", "Department", "Location", "Group"]
MAX_RESULTS = 100

# UI Configuration
FINDER_WIDTH = 400
FINDER_HEIGHT = 44
RESULTS_MAX_HEIGHT = 280
ITEM_HEIGHT = 36

# Theme (matching AddressBook light theme)
THEME = {
    "bg": "#FFFFFF",
    "surface": "#FFFFFF",
    "surface2": "#EEF1F6",
    "border": "#D8DCE6",
    "text": "#1A1D23",
    "text_sub": "#6B7280",
    "accent": "#3B7DD8",
    "accent_soft": "#D6E6FA",
    "card_hover": "#E3EDFB",
    # "selected_bg": "#3B7DD8",
    "selected_bg": "#FFFFFF",
    "selected_text": "#FFFFFF",
    "search_bg": "#FFFFFF",
    "divider": "#E2E6EE",
    "tag_bg": "#EEF1F6",
    "shadow": "rgba(0, 0, 0, 0.15)",
}

# Toast notification
TOAST_DURATION_MS = 1800