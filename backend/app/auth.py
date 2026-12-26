import ipaddress
import re
import threading
import time
import unicodedata
from collections import OrderedDict, deque
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.config import JWT_EXPIRE_MINUTES, JWT_SECRET, TRUST_PROXY
from app.database import get_db
from app.models import User

JWT_ALGORITHM = "HS256"
RATE_LIMIT_ATTEMPTS = 10
RATE_LIMIT_WINDOW_SECONDS = 300

bearer_scheme = HTTPBearer(auto_error=False)
_dummy_hash = bcrypt.hashpw(b"nexagear-dummy-password", bcrypt.gensalt())


class RateLimiter:
    def __init__(self, max_attempts: int, window_seconds: int, max_keys: int = 10000):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.max_keys = max_keys
        self.attempts: OrderedDict[str, deque[float]] = OrderedDict()
        self.lock = threading.Lock()

    def _prune(self, key: str, now: float) -> deque[float]:
        timestamps = self.attempts.get(key)
        if timestamps is None:
            timestamps = deque()
            self.attempts[key] = timestamps
        while timestamps and timestamps[0] <= now - self.window_seconds:
            timestamps.popleft()
        self.attempts.move_to_end(key)
        while len(self.attempts) > self.max_keys:
            self.attempts.popitem(last=False)
        return timestamps

    def check(self, limits: list[tuple[str, int]]) -> None:
        now = time.monotonic()
        with self.lock:
            for key, limit in limits:
                if len(self._prune(key, now)) >= limit:
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail=(
                            "تعداد تلاش‌ها بیش از حد مجاز است؛ "
                            "چند دقیقه دیگر دوباره تلاش کنید"
                        ),
                    )

    def record_failure(self, keys: list[str]) -> None:
        now = time.monotonic()
        with self.lock:
            for key in keys:
                self._prune(key, now).append(now)

    def clear(self, keys: list[str]) -> None:
        with self.lock:
            for key in keys:
                self.attempts.pop(key, None)

    def reset(self) -> None:
        with self.lock:
            self.attempts.clear()


auth_rate_limiter = RateLimiter(RATE_LIMIT_ATTEMPTS, RATE_LIMIT_WINDOW_SECONDS)
EMAIL_RATE_LIMIT = 10
IP_RATE_LIMIT = 50


def _client_ip(request: Request) -> str:
    if TRUST_PROXY:
        forwarded = request.headers.get("x-forwarded-for", "")
        candidate = forwarded.split(",")[0].strip()
        try:
            return str(ipaddress.ip_address(candidate))
        except ValueError:
            pass
    return request.client.host if request.client else "unknown"


def _rate_keys(request: Request, action: str, email: str) -> list[str]:
    return [f"{action}:ip:{_client_ip(request)}", f"{action}:email:{email}"]


def check_auth_rate_limit(request: Request, action: str, email: str) -> None:
    ip_key, email_key = _rate_keys(request, action, email)
    auth_rate_limiter.check([(ip_key, IP_RATE_LIMIT), (email_key, EMAIL_RATE_LIMIT)])


def record_auth_failure(request: Request, action: str, email: str) -> None:
    auth_rate_limiter.record_failure(_rate_keys(request, action, email))


def clear_auth_failures(request: Request, action: str, email: str) -> None:
    auth_rate_limiter.clear(_rate_keys(request, action, email))


def _normalize_password(password: str) -> bytes:
    return unicodedata.normalize("NFC", password).encode("utf-8")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(_normalize_password(password), bcrypt.gensalt()).decode(
        "utf-8"
    )


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(
            _normalize_password(password), password_hash.encode("utf-8")
        )
    except ValueError:
        return False


def verify_dummy_password(password: str) -> None:
    try:
        bcrypt.checkpw(_normalize_password(password), _dummy_hash)
    except ValueError:
        return


def create_access_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": datetime.now(UTC) + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="برای انجام این کار باید وارد حساب خود شوید",
        )
    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
        if not isinstance(payload["exp"], int) or isinstance(payload["exp"], bool):
            raise TypeError("invalid expiry")
        if not isinstance(payload["sub"], str) or not re.fullmatch(
            r"[0-9]{1,10}", payload["sub"]
        ):
            raise ValueError("invalid subject")
        user_id = int(payload["sub"])
        if not 1 <= user_id <= 4294967295:
            raise ValueError("invalid subject")
    except (InvalidTokenError, KeyError, TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="توکن نامعتبر یا منقضی شده است",
        )
    try:
        user = db.get(User, user_id)
    except LookupError:
        user = None
    if user is None or user.role not in ("user", "admin"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="توکن نامعتبر یا منقضی شده است",
        )
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="دسترسی فقط برای مدیر مجاز است",
        )
    return current_user
