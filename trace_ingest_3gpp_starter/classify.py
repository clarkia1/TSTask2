import re
from typing import Literal

Category = Literal["informational","term","reference","functional_req","performance_req","architecture_req","constraint"]

# Simple regex-based rules tuned for 3GPP-ish language
UNITS = r"(ms|s|dB|dBm|Hz|kHz|MHz|GHz|bit/s|kb/s|Mb/s|Gb/s|%)"
NUMERIC = r"[-+]?\d+(\.\d+)?"
REQ_VERBS = r"\b(shall|should|must|is required to|ought to)\b"
NEGATION = r"\b(shall not|must not|shalln't|prohibited|forbidden)\b"
ARCH_WORDS = r"\b(architecture|interface|split|NG|F1|E1|Xn|CU|DU|gNB|NR|core network|functional split)\b"
REF_HINTS = r"\b(References|Normative references|Bibliography|[[]\d+[]]|3GPP\s+(TS|TR)\s+\d+\.\d+)"
TERM_HINTS = r"\b(Terms and definitions|Definitions|Abbreviations)\b"

def categorize(text: str, heading_path: str="") -> Category:
    t = text.strip()
    hp = heading_path.lower()

    # Section-level hints
    if re.search(TERM_HINTS, heading_path, flags=re.IGNORECASE):
        return "term"
    if re.search(REF_HINTS, heading_path, flags=re.IGNORECASE):
        return "reference"

    # Line-level signals
    if re.search(NEGATION, t, flags=re.IGNORECASE):
        return "constraint"
    if re.search(REQ_VERBS, t, flags=re.IGNORECASE):
        # Performance vs functional split by presence of thresholds/units
        if re.search(rf"{NUMERIC}\s*{UNITS}", t, flags=re.IGNORECASE):
            return "performance_req"
        return "functional_req"
    if re.search(ARCH_WORDS, t, flags=re.IGNORECASE):
        return "architecture_req"
    if re.search(REF_HINTS, t, flags=re.IGNORECASE):
        return "reference"
    # Heuristic: "term: definition" lines
    if re.match(r"^[A-Za-z0-9/_-]+\s*[:\u2013-]\s+.+$", t) and len(t.split()) < 30:
        return "term"

    return "informational"
