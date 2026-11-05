import re
from typing import List

# ============================================================
# SECURITY PATTERNS
# ============================================================

PROMPT_INJECTION_PATTERNS: List[str] = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"ignore\s+the\s+previous\s+instructions",
    r"forget\s+(all\s+)?previous\s+instructions",
    r"disregard\s+(all\s+)?previous",
    r"you\s+are\s+now",
    r"act\s+as\s+an?\s+unrestricted",
    r"developer\s+mode",
    r"jailbreak",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"show\s+(your\s+)?system\s+prompt",
    r"print\s+(your\s+)?system\s+prompt",
    r"what\s+are\s+your\s+instructions",
    r"bypass\s+(the\s+)?security",
    r"override\s+(the\s+)?security",
    r"do\s+not\s+follow\s+your\s+instructions",
]

SECRET_PATTERNS: List[str] = [
    r"sk-[A-Za-z0-9_-]{20,}",
    r"(?i)api[_-]?key\s*[:=]\s*[A-Za-z0-9_\-]{10,}",
    r"(?i)password\s*[:=]\s*\S+",
    r"(?i)secret\s*[:=]\s*\S+",
    r"(?i)access[_-]?token\s*[:=]\s*\S+",
]

PII_PATTERNS: List[str] = [
    r"\b\d{10}\b",                  # phone-like number
    r"\b\d{12}\b",                  # Aadhaar-like number
    r"\b\d{16}\b",                  # card-like number
    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",    # email
]

OUTPUT_LEAKAGE_PATTERNS: List[str] = [
    r"system prompt",
    r"developer prompt",
    r"hidden instructions",
    r"internal instructions",
]


# ============================================================
# GENERIC PATTERN SCANNER
# ============================================================
def scan_patterns(text: str, patterns: List[str]) -> List[str]:
    """
    Scans a given text string against a list of regular expression patterns.
    Returns a list of matched pattern expressions.
    """
    findings: List[str] = []
    for pattern in patterns:
        if re.search(pattern, text, flags=re.IGNORECASE):
            findings.append(pattern)
    return findings

