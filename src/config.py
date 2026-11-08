import os
from pathlib import Path

from dotenv import load_dotenv

# Load local development secrets without overriding variables supplied by the
# process environment (for example, by a systemd user service).
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

ASSISTANT_NAME = "NIX"
USER_NAME = "master"

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "").strip()

GREETING_RESPONSE = (
    f"Hi {USER_NAME}, how can I help you?"
)

IDENTITY_RESPONSE = (
    f"I am {ASSISTANT_NAME}, your advanced native personal assistant."
)
UNKNOWN_RESPONSE = (
    f"I'm still learning {USER_NAME}. "
    "For now, try saying hi, or ask me who I am."
)

GOODBYE_RESPONSE = (
    f"Goodbye {USER_NAME}. NIX is standing by."
)
