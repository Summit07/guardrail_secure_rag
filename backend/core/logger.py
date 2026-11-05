import time
from pathlib import Path
from typing import List, Dict, Optional
from config import LOG_FILE


def security_log(event: str, details: str) -> None:
    """
    Appends a formatted, timestamped security event to the security audit log file.
    """
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    message = f"[{timestamp}] {event} | {details}\n"
    
    # Ensure parent directory exists
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    
    with open(LOG_FILE, "a", encoding="utf-8") as file:
        file.write(message)


def read_security_logs(limit: int = 50, event_filter: Optional[str] = None) -> List[Dict[str, str]]:
    """
    Reads and parses the most recent security log entries.
    Useful for Swagger UI auditing and evaluation.
    """
    if not LOG_FILE.exists():
        return []

    entries: List[Dict[str, str]] = []
    lines = LOG_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()

    for line in reversed(lines):
        line = line.strip()
        if not line or not line.startswith("["):
            continue
        try:
            # Format: [timestamp] EVENT | details
            timestamp_part, rest = line.split("] ", 1)
            timestamp = timestamp_part.lstrip("[")
            if " | " in rest:
                event, details = rest.split(" | ", 1)
            else:
                event, details = rest, ""

            if event_filter and event_filter.upper() not in event.upper():
                continue

            entries.append({
                "timestamp": timestamp,
                "event": event.strip(),
                "details": details.strip(),
                "raw": line
            })

            if len(entries) >= limit:
                break
        except Exception:
            continue

    return entries


def clear_security_logs() -> dict:
    """
    Clears the security log file.
    """
    if LOG_FILE.exists():
        LOG_FILE.write_text("", encoding="utf-8")
        return {"message": "Security logs cleared successfully."}
    return {"message": "Security log file does not exist yet."}

