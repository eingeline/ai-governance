import re
PATTERNS = [r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", r"\b\d{3}[- ]\d{2}[- ]\d{4}\b", r"(?<!\w)(?:\+?1[-. ]?)?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?!\w)", r"\b(?:\d[ -]*?){13,19}\b", r"\b(?:sk|pk|api|token)[-_][A-Za-z0-9_-]{12,}\b"]
def sensitive(text):
    return any(re.search(pattern, text, re.I) for pattern in PATTERNS)
