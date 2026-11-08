# NIX

NIX is a personal hybrid voice assistant built natively for Linux Mint.

It combines fast local desktop control with optional online AI and live web search. NIX is designed to run as a background startup application, respond through push-to-talk voice input, speak its answers, and help manage everyday tasks directly on a Linux desktop.

## Features

- Push-to-talk voice input using the Right Alt key.
- Speech-to-text transcription.
- Natural text-to-speech responses.
- Offline desktop commands for time, date, system health, RAM, CPU, disk space, and uptime.
- Application launching.
- Persistent local memory for names, preferences, and facts.
- Online AI responses using Groq.
- Live web search using Tavily.
- Create folders and text files in approved user directories.
- Search for files and folders across Desktop, Documents, Downloads, Pictures, Music, and Videos.
- Open matching files and folders using the system default application.
- Move a uniquely matched file or folder to Trash instead of permanently deleting it.
- Linux Mint startup integration.
- Custom spoken startup sequence:
  - System initialising.
  - Systems perfect.
  - System is ready.

## Example Commands

```text
What time is it?
Check my system status.
Open Firefox.
Create a folder called Projects in Documents.
Create a file called ideas.txt in Desktop.
Find my resume.
Delete the folder Test NIX.
Who is the Prime Minister of India?
What is the weather in Delhi?
Remember that I prefer dark mode.
What do you remember about me?
Goodbye.
```

## Project Structure

```text
NIX/
├── src/
│   ├── main.py              # Main command router and voice loop
│   ├── audio.py             # Push-to-talk recording
│   ├── stt.py               # Speech-to-text
│   ├── tts.py               # Text-to-speech
│   ├── online_ai.py         # Groq AI integration
│   ├── web_search.py        # Tavily live web search
│   ├── file_manager.py      # Safe file and folder operations
│   ├── app_launcher.py      # Application launcher
│   ├── memory.py            # Local persistent memory
│   ├── system_info.py       # CPU, RAM, disk, and uptime information
│   └── config.py            # Assistant configuration
├── voices/                  # Local Piper voice model
├── data/                    # Runtime data and logs
├── requirements.txt
└── start_nix.sh             # Background startup launcher
```

## Security and Privacy

NIX stores personal memory locally and restricts file operations to common home folders:

- Desktop
- Documents
- Downloads
- Pictures
- Music
- Videos

Files are moved to Trash rather than permanently deleted. API keys and personal memory files should never be committed to GitHub. Store API keys in the ignored local `.env` file or in the process environment.

## Requirements

- Linux Mint Cinnamon
- Python 3
- A working microphone and speakers
- Groq API key for online AI
- Tavily API key for live web search

## Configure API keys

Copy the example file and add your own provider keys:

```bash
cp .env.example .env
chmod 600 .env
```

Edit `.env` and replace the placeholder values. NIX reads the keys from this file when it starts. You can also provide `GROQ_API_KEY` and `TAVILY_API_KEY` directly in the process environment; environment values take precedence. Groq enables online AI, while Tavily adds live web-search context. Either service can be left unset.

## Run NIX

```bash
cd ~/NIX
source .venv/bin/activate
python src/main.py
```

## License

This project is currently for personal and educational use.
