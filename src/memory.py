# src/memory.py
import json
import os
from typing import Any, Dict, List, Optional

MEMORY_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "memory.json",
)

DEFAULT_MEMORY: Dict[str, Any] = {
    "user_name": None,
    "preferences": [],
    "facts": [],
}


def load_memory() -> Dict[str, Any]:
    if not os.path.exists(MEMORY_FILE):
        return DEFAULT_MEMORY.copy()
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Ensure all expected keys exist
        for key in DEFAULT_MEMORY:
            if key not in data:
                data[key] = DEFAULT_MEMORY[key]
        return data
    except Exception:
        return DEFAULT_MEMORY.copy()


def save_memory(memory: Dict[str, Any]) -> None:
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, indent=2, ensure_ascii=False)


def set_user_name(memory: Dict[str, Any], name: str) -> None:
    memory["user_name"] = name.strip().title()
    save_memory(memory)


def add_preference(memory: Dict[str, Any], preference: str) -> None:
    pref = preference.strip()
    if pref and pref not in memory["preferences"]:
        memory["preferences"].append(pref)
        save_memory(memory)


def add_fact(memory: Dict[str, Any], fact: str) -> None:
    f = fact.strip()
    if f and f not in memory["facts"]:
        memory["facts"].append(f)
        save_memory(memory)


def get_memory_summary(memory: Dict[str, Any]) -> str:
    parts: List[str] = []
    if memory.get("user_name"):
        parts.append(f"User name: {memory['user_name']}")
    if memory.get("preferences"):
        parts.append("Preferences: " + ", ".join(memory["preferences"]))
    if memory.get("facts"):
        parts.append("Facts: " + ", ".join(memory["facts"]))
    if not parts:
        return "No persistent memory yet."
    return "; ".join(parts)