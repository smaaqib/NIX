from __future__ import annotations

import time

import psutil


BYTES_IN_GB = 1024**3


def to_gb(value_in_bytes: int | float) -> float:
    """Convert bytes to gigabytes."""
    return round(value_in_bytes / BYTES_IN_GB, 1)


def get_ram_status(include_available: bool = False) -> str:
    """Return current RAM usage in NIX's voice-friendly style."""
    memory = psutil.virtual_memory()

    used_gb = to_gb(memory.used)
    total_gb = to_gb(memory.total)
    available_gb = to_gb(memory.available)

    response = (
        f"RAM usage is {used_gb} GB out of {total_gb} GB, "
        f"which is {memory.percent:.0f} percent in total."
    )

    if include_available:
        response += f" You have {available_gb} GB of RAM available."

    return response


def get_cpu_status() -> str:
    """Return current overall CPU usage."""
    usage_percent = psutil.cpu_percent(interval=1)

    return f"CPU usage is currently {usage_percent:.0f} percent."


def get_disk_status() -> str:
    """Return usage of the main Linux storage partition."""
    disk = psutil.disk_usage("/")

    used_gb = to_gb(disk.used)
    free_gb = to_gb(disk.free)
    total_gb = to_gb(disk.total)

    return (
        f"Your main storage is {used_gb} GB used out of {total_gb} GB, "
        f"which is {disk.percent:.0f} percent in total. "
        f"You have {free_gb} GB free."
    )


def get_uptime_status() -> str:
    """Return how long the computer has been running."""
    uptime_seconds = int(time.time() - psutil.boot_time())

    days, remaining = divmod(uptime_seconds, 86_400)
    hours, remaining = divmod(remaining, 3_600)
    minutes, _ = divmod(remaining, 60)

    parts: list[str] = []

    if days > 0:
        day_word = "day" if days == 1 else "days"
        parts.append(f"{days} {day_word}")

    if hours > 0:
        hour_word = "hour" if hours == 1 else "hours"
        parts.append(f"{hours} {hour_word}")

    minute_word = "minute" if minutes == 1 else "minutes"
    parts.append(f"{minutes} {minute_word}")

    if len(parts) == 1:
        duration = parts[0]
    elif len(parts) == 2:
        duration = f"{parts[0]} and {parts[1]}"
    else:
        duration = f"{parts[0]}, {parts[1]}, and {parts[2]}"

    return f"Your computer has been running for {duration}."


def get_full_system_status() -> str:
    """Return NIX's concise full system report."""
    return " ".join(
        [
            get_cpu_status(),
            get_ram_status(),
            get_disk_status(),
            get_uptime_status(),
        ]
    )