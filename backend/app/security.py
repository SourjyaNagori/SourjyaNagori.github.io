import re

from fastapi import HTTPException

# Patterns that catch shell scripts, command substitution, XSS, PHP/Python code, and SQLi probes
MALICIOUS_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("shell shebang or command chaining", re.compile(r"(#!/|;\s*(rm|sh|bash|wget|curl|chmod|chown|python|perl|nc)\b|\|\s*(sh|bash|zsh|powershell)\b|&&|\|\|)", re.I)),
    ("command substitution or backticks", re.compile(r"(\$\([^\)]+\)|`[^`]+`)")),
    ("system binary or reverse shell reference", re.compile(r"(/bin/(ba)?sh|/dev/tcp/|cmd\.exe|powershell(\.exe)?|rm\s+-rf|chmod\s+\+x|base64\s+-d|nc\s+-e)", re.I)),
    ("HTML/script injection", re.compile(r"(<\s*script|<\s*/\s*script|<\s*iframe|<\s*svg|<\s*object|<\s*img|javascript:|on(error|load|click|mouseover)\s*=)", re.I)),
    ("embedded code execution", re.compile(r"(<\?php|\beval\s*\(|\bexec\s*\(|\bos\.system\s*\(|\bsubprocess\b|__import__\s*\()", re.I)),
    ("SQL injection syntax", re.compile(r"(\bunion\s+select\b|\bdrop\s+table\b|\bdelete\s+from\b|'\s*or\s*'1'\s*=\s*'1)", re.I)),
]

PHONE_ALLOWED_RE = re.compile(r"^[0-9+\-\s()]{7,24}$")
AVATAR_DATA_URI_RE = re.compile(r"^data:image/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]+$")


def validate_safe_text(value: str, field_name: str, allow_newlines: bool = False) -> str:
    """Rejects control bytes, raw HTML tags, shell scripts, and code payloads."""
    cleaned = value.strip()
    if "\x00" in cleaned:
        raise HTTPException(status_code=422, detail=f"Invalid characters detected in {field_name}.")

    for ch in cleaned:
        code = ord(ch)
        if code < 32 and not (allow_newlines and ch in ("\n", "\r", "\t")):
            raise HTTPException(status_code=422, detail=f"Unsupported control characters in {field_name}.")

    if "<" in cleaned or ">" in cleaned:
        raise HTTPException(
            status_code=422,
            detail=f"HTML or angle-bracket tags are not allowed in {field_name}.",
        )

    for label, pattern in MALICIOUS_PATTERNS:
        if pattern.search(cleaned):
            raise HTTPException(
                status_code=422,
                detail=f"Blocked unsafe input ({label}) in {field_name}. Plain text messages only.",
            )

    return cleaned


def validate_mobile_number(phone: str) -> str:
    cleaned = phone.strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="Please enter a valid mobile number.")
    if not PHONE_ALLOWED_RE.match(cleaned):
        raise HTTPException(
            status_code=422,
            detail="Mobile number can only include digits, spaces, +, -, and parentheses.",
        )
    digits_only = re.sub(r"\D", "", cleaned)
    if len(digits_only) < 7 or len(digits_only) > 15:
        raise HTTPException(
            status_code=422,
            detail="Mobile number must contain between 7 and 15 digits.",
        )
    return cleaned


def validate_avatar_url(avatar_url: str) -> str:
    cleaned = avatar_url.strip()
    if not cleaned:
        return ""
    if len(cleaned) > 450_000:
        raise HTTPException(
            status_code=422,
            detail="Profile image is too large after compression. Please choose a smaller photo.",
        )
    if cleaned.startswith(("https://", "http://", "./assets/", "/assets/")):
        return cleaned
    if AVATAR_DATA_URI_RE.match(cleaned):
        return cleaned
    raise HTTPException(
        status_code=422,
        detail="Avatar must be a valid uploaded image (JPG, PNG, WebP) or image URL.",
    )