# app_launcher.py
import subprocess
from typing import Optional, Tuple

# ----------------------------------------------------------------------
# App allowlist: spoken aliases -> (launcher_command, display_name)
# ----------------------------------------------------------------------
APP_ALLOWLIST = {
    # Brave
    "brave origin": ("gtk-launch brave-origin.desktop", "Brave Origin"),
    "brave-origin": ("gtk-launch brave-origin.desktop", "Brave Origin"),
    "brave": ("gtk-launch brave-origin.desktop", "Brave Origin"),

    # Steam
    "steam": ("gtk-launch steam.desktop", "Steam"),

    # Terminal
    "terminal": ("gtk-launch org.gnome.Terminal.desktop", "Terminal"),
    "command line": ("gtk-launch org.gnome.Terminal.desktop", "Terminal"),
    "command prompt": ("gtk-launch org.gnome.Terminal.desktop", "Terminal"),

    # Files / Nemo
    "files": ("gtk-launch nemo.desktop", "Files"),
    "file manager": ("gtk-launch nemo.desktop", "Files"),
    "nemo": ("gtk-launch nemo.desktop", "Files"),

    # WhatsApp / WhatsDesk
    "whatsapp": ("gtk-launch whatsdesk_whatsdesk.desktop", "WhatsApp"),
    "whatsdesk": ("gtk-launch whatsdesk_whatsdesk.desktop", "WhatsApp"),

    # VS Code
    "vs code": ("gtk-launch code.desktop", "Visual Studio Code"),
    "visual studio code": ("gtk-launch code.desktop", "Visual Studio Code"),
    "code": ("gtk-launch code.desktop", "Visual Studio Code"),

    # Perplexity
    "perplexity": ("gtk-launch WebApp-Perplexity9602.desktop", "Perplexity"),

    # ChatGPT
    "chatgpt": ("gtk-launch WebApp-ChatGPT9689.desktop", "ChatGPT"),
    "chat gpt": ("gtk-launch WebApp-ChatGPT9689.desktop", "ChatGPT"),

    # Theatre
    "theatre": ("gtk-launch WebApp-Theatre7119.desktop", "Theatre"),

    # Minecraft
    "minecraft": ("gtk-launch io.mrarm.mcpelauncher.desktop", "Minecraft"),
    "minecraft bedrock": ("gtk-launch io.mrarm.mcpelauncher.desktop", "Minecraft"),
    "bedrock": ("gtk-launch io.mrarm.mcpelauncher.desktop", "Minecraft"),

    # OnlyOffice
    "onlyoffice": ("/snap/bin/onlyoffice-desktopeditors", "OnlyOffice"),
    "only office": ("/snap/bin/onlyoffice-desktopeditors", "OnlyOffice"),
    "document editor": ("/snap/bin/onlyoffice-desktopeditors", "OnlyOffice"),

    # Coda
    "coda": ("gtk-launch WebApp-Coda6768.desktop", "Coda"),

    # VLC
    "vlc": ("gtk-launch vlc.desktop", "VLC"),
    "video player": ("gtk-launch vlc.desktop", "VLC"),
    "media player": ("gtk-launch vlc.desktop", "VLC"),

    # Waydroid
    "waydroid": ("gtk-launch Waydroid.desktop", "Waydroid"),
    "android emulator": ("gtk-launch Waydroid.desktop", "Waydroid"),
}

# ----------------------------------------------------------------------
# Opening phrases
# ----------------------------------------------------------------------
OPEN_PHRASES = [
    "open",
    "launch",
    "start",
    "run",
    "bring up",
    "fire up",
    "show me",
    "get me",
]


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def detect_app_command(text: str) -> Optional[str]:
    """
    If text is an app-launch command, return the matched app key.
    Otherwise return None.
    """
    norm = _normalize(text)

    # Check if it starts with an opening phrase
    starts_with_open = any(norm.startswith(p + " ") or norm == p for p in OPEN_PHRASES)
    if not starts_with_open:
        return None

    # Strip opening phrase
    for p in sorted(OPEN_PHRASES, key=len, reverse=True):
        if norm.startswith(p + " "):
            rest = norm[len(p):].strip()
            break
        elif norm == p:
            rest = ""
            break
    else:
        rest = norm

    if not rest:
        return None

    # Try direct match
    if rest in APP_ALLOWLIST:
        return rest

    # Try substring match (e.g. "open my vs code" -> "vs code")
    for key in APP_ALLOWLIST:
        if key in rest:
            return key

    return None


def launch_app(app_key: str) -> Tuple[bool, str]:
    """
    Launch the app corresponding to app_key.
    Returns (success, display_message).
    """
    if app_key not in APP_ALLOWLIST:
        return False, f"Unknown app: {app_key}"

    cmd, display_name = APP_ALLOWLIST[app_key]

    try:
        # Launch in background, do not wait
        subprocess.Popen(
            cmd,
            shell=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True, f"Opening {display_name}."
    except Exception as e:
        return False, f"Failed to launch {display_name}: {e}"