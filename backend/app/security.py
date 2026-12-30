import base64
import re
import secrets
from urllib.parse import urlparse

from fastapi import HTTPException
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

MALICIOUS_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("shell shebang or command chaining", re.compile(r"(#!/|;\s*(rm|sh|bash|wget|curl|chmod|chown|python|perl|nc)\b|\|\s*(sh|bash|zsh|powershell)\b|&&|\|\|)", re.I)),
    ("command substitution or backticks", re.compile(r"(\$\([^\)]+\)|`[^`]+`)")),
    ("system binary or reverse shell reference", re.compile(r"(/bin/(ba)?sh|/dev/tcp/|cmd\.exe|powershell(\.exe)?|rm\s+-rf|chmod\s+\+x|base64\s+-d|nc\s+-e)", re.I)),
    ("HTML/script injection", re.compile(r"(<\s*script|<\s*/\s*script|<\s*iframe|<\s*svg|<\s*object|<\s*img|javascript:|on(error|load|click|mouseover)\s*=)", re.I)),
    ("embedded code execution", re.compile(r"(<\?php|\beval\s*\(|\bexec\s*\(|\bos\.system\s*\(|\bsubprocess\b|__import__\s*\()", re.I)),
    ("SQL injection syntax", re.compile(r"(\bunion\s+select\b|\bdrop\s+table\b|\bdelete\s+from\b|'\s*or\s*'1'\s*=\s*'1)", re.I)),
]

PHONE_ALLOWED_RE = re.compile(r"^[0-9+\-\s()]{7,24}$")
IMAGE_DATA_URI_RE = re.compile(r"^data:image/(jpeg|jpg|png|webp);base64,[A-Za-z0-9+/=]+$")
CAPTCHA_TTL_SECONDS = 300


def validate_safe_text(value: str, field_name: str, allow_newlines: bool = False) -> str:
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


def validate_optional_phone(phone: str, label: str = "Contact number") -> str:
    cleaned = phone.strip()
    if not cleaned:
        return ""
    if not PHONE_ALLOWED_RE.match(cleaned):
        raise HTTPException(
            status_code=422,
            detail=f"{label} can only include digits, spaces, +, -, and parentheses.",
        )
    digits_only = re.sub(r"\D", "", cleaned)
    if len(digits_only) < 7 or len(digits_only) > 15:
        raise HTTPException(
            status_code=422,
            detail=f"{label} must contain between 7 and 15 digits.",
        )
    return cleaned


def format_whatsapp_link(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if not digits:
        return ""
    return f"https://wa.me/{digits}"


def generate_contact_captcha(secret_key: str) -> dict[str, object]:
    """Creates a signed SVG math captcha image (base64 data URI) with subtle visual noise."""
    a = secrets.randbelow(11) + 9   # 9..19
    b = secrets.randbelow(8) + 1    # 1..8
    op = secrets.choice(["+", "-"])
    answer = a + b if op == "+" else a - b

    expr = f"{a} {op} {b} = ?"
    chars_svg = []
    x = 18
    for ch in expr:
        if ch == " ":
            x += 10
            continue
        rot = secrets.randbelow(19) - 9
        y = 30 + (secrets.randbelow(5) - 2)
        color = "#34d399" if ch in ("+", "-", "=") else "#e8eef5"
        chars_svg.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-family="monospace" '
            f'font-size="21" font-weight="700" transform="rotate({rot} {x} {y})">{ch}</text>'
        )
        x += 15

    lines_svg = []
    for _ in range(3):
        x1, y1 = secrets.randbelow(45), secrets.randbelow(44)
        x2, y2 = 120 + secrets.randbelow(50), secrets.randbelow(44)
        lines_svg.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="#38bdf8" stroke-opacity="0.32" stroke-width="1.3" />'
        )

    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="176" height="46" viewBox="0 0 176 46">'
        '<rect width="176" height="46" rx="8" fill="#0d1420" stroke="#253447" stroke-width="1.5"/>'
        + "".join(lines_svg)
        + "".join(chars_svg)
        + "</svg>"
    )
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")

    serializer = URLSafeTimedSerializer(secret_key, salt="portfolio-contact-captcha")
    token = serializer.dumps({"ans": str(answer), "n": secrets.token_hex(4)})
    return {
        "token": token,
        "captcha_image": f"data:image/svg+xml;base64,{b64}",
        "expires_in": CAPTCHA_TTL_SECONDS,
    }


def verify_contact_captcha(token: str, answer: str, secret_key: str) -> None:
    if not token or not answer.strip():
        raise HTTPException(status_code=422, detail="Please enter the captcha answer.")
    serializer = URLSafeTimedSerializer(secret_key, salt="portfolio-contact-captcha")
    try:
        data = serializer.loads(token, max_age=CAPTCHA_TTL_SECONDS)
    except SignatureExpired:
        raise HTTPException(status_code=400, detail="Captcha expired. Click refresh and try again.")
    except BadSignature:
        raise HTTPException(status_code=400, detail="Invalid captcha session. Please refresh.")

    expected = str(data.get("ans") or "")
    if not secrets.compare_digest(expected, answer.strip()):
        raise HTTPException(status_code=422, detail="Incorrect captcha answer. Please try again.")


def validate_website_url(url: str) -> tuple[str, str]:
    cleaned = url.strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="Please enter a live website URL.")
    if any(ch in cleaned for ch in ('"', "'", "<", ">", "\n", "\r", " ")):
        raise HTTPException(status_code=422, detail="Website URL contains invalid characters.")

    lowered = cleaned.lower()
    if lowered.startswith(("javascript:", "data:", "vbscript:", "file:")):
        raise HTTPException(status_code=422, detail="Only http:// and https:// website URLs are allowed.")

    if not lowered.startswith(("https://", "http://")):
        cleaned = "https://" + cleaned

    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or "." not in parsed.netloc:
        raise HTTPException(status_code=422, detail="Please enter a valid full website URL (e.g. https://example.com).")

    host_label = parsed.netloc.replace("www.", "")
    return cleaned, host_label


def _validate_image_source(url: str, max_len: int, label: str) -> str:
    cleaned = url.strip()
    if not cleaned:
        return ""
    if len(cleaned) > max_len:
        raise HTTPException(
            status_code=422,
            detail=f"{label} is too large after compression. Please use a smaller file or image URL.",
        )
    if cleaned.startswith(("https://", "http://", "./assets/", "/assets/")):
        if any(ch in cleaned for ch in ('"', "'", "<", ">", "\n", "\r")):
            raise HTTPException(status_code=422, detail=f"{label} URL contains invalid characters.")
        return cleaned
    if IMAGE_DATA_URI_RE.match(cleaned):
        return cleaned
    raise HTTPException(
        status_code=422,
        detail=f"{label} must be a valid uploaded image (JPG, PNG, WebP) or https:// image URL.",
    )


def validate_avatar_url(avatar_url: str) -> str:
    return _validate_image_source(avatar_url, max_len=450_000, label="Profile photo")


def validate_bg_image_url(bg_image_url: str) -> str:
    return _validate_image_source(bg_image_url, max_len=950_000, label="Background image")