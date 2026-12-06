# All the project's settings in one place.
# The other files import these, so a value only needs changing here.

from pathlib import Path

# The database file always sits next to this file, wherever you start the app from.
# (__file__ is this file's own path; .parent is the folder it is in.)
DATABASE = Path(__file__).resolve().parent / "agentguard.db"

# How long a login lasts, in minutes
SESSION_MINUTES = 60

# How long the one-time login token works, in seconds (it is used straight away after login)
LOGIN_TOKEN_SECONDS = 30

# Name of the browser cookie that holds the session ID
COOKIE_NAME = "agentguard_session"

# The local AI model, run by Ollama on this computer
MODEL = "llama3.2"
OLLAMA_URL = "http://localhost:11434"

# Where the two apps run
API_URL = "http://localhost:8000"   # FastAPI (main.py)
APP_URL = "http://localhost:8501"   # Streamlit (login.py)
