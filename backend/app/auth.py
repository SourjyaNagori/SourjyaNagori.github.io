import secrets

from fastapi import Cookie, HTTPException
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.config import get_settings

SESSION_COOKIE_NAME = "portfolio_admin_session"
SESSION_MAX_AGE_SECONDS = 60 * 60 * 12  # 12 hours


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(get_settings().secret_key, salt="portfolio-admin-auth")


def verify_admin_credentials(username: str, password: str) -> bool:
    settings = get_settings()
    user_ok = secrets.compare_digest(username.strip(), settings.admin_username)
    pass_ok = secrets.compare_digest(password, settings.admin_password)
    return user_ok and pass_ok


def create_session_token(username: str) -> str:
    return _serializer().dumps({"sub": username})


def read_session_token(token: str | None) -> str | None:
    if not token:
        return None
    try:
        data = _serializer().loads(token, max_age=SESSION_MAX_AGE_SECONDS)
        return str(data.get("sub") or "")
    except (BadSignature, SignatureExpired):
        return None


def require_admin_api(
    portfolio_admin_session: str | None = Cookie(default=None),
) -> str:
    user = read_session_token(portfolio_admin_session)
    if not user:
        raise HTTPException(status_code=401, detail="Admin authentication required")
    return user