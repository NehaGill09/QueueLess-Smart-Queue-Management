import hashlib
import hmac
import secrets
import jwt
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .config import settings

bearer = HTTPBearer(auto_error=False)
def _password_hash(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240000)

def verify_admin(email: str, password: str) -> bool:
    expected_email = settings.admin_email.lower()
    salt = settings.admin_password_salt.encode() or b"queueless-local-dev"
    expected = _password_hash(settings.admin_password, salt)
    return hmac.compare_digest(email.lower(), expected_email) and hmac.compare_digest(_password_hash(password, salt), expected)

def issue_token(subject: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": subject, "iat": now, "exp": now + timedelta(hours=8)}, settings.jwt_secret, algorithm="HS256")

def require_staff(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    if not credentials:
        raise HTTPException(401, "Staff sign-in required", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
        return str(payload["sub"])
    except (jwt.InvalidTokenError, KeyError) as exc:
        raise HTTPException(401, "Invalid or expired staff session") from exc
