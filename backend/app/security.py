import hashlib, hmac, jwt
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from .config import settings
from .database import SessionLocal, StaffUser

bearer = HTTPBearer(auto_error=False)

def hash_password(password: str) -> str:
    salt = settings.admin_password_salt.encode() or b"queueless-local-dev"
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 240000).hex()

def verify_password(password: str, encoded: str) -> bool:
    return hmac.compare_digest(hash_password(password), encoded)

def issue_token(subject: str, role: str = "staff") -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": subject, "role": role, "iat": now, "exp": now + timedelta(hours=8)}, settings.jwt_secret, algorithm="HS256")

def current_staff(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if not credentials:
        raise HTTPException(401, "Staff sign-in required", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
        subject = str(payload["sub"])
    except (jwt.InvalidTokenError, KeyError) as exc:
        raise HTTPException(401, "Invalid or expired staff session") from exc
    with SessionLocal() as db:
        user = db.scalar(select(StaffUser).where(StaffUser.email == subject, StaffUser.active.is_(True)))
        if not user:
            raise HTTPException(401, "Staff account is inactive or no longer exists")
        return {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role}

def require_staff(user: dict = Depends(current_staff)) -> dict:
    return user

def require_admin(user: dict = Depends(current_staff)) -> dict:
    if user["role"] != "admin":
        raise HTTPException(403, "Administrator access required")
    return user
