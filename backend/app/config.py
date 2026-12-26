import os
from urllib.parse import quote_plus, urlsplit

from dotenv import load_dotenv

load_dotenv()

_raw_environment = os.getenv("ENVIRONMENT", "development").strip().lower()
ENVIRONMENT = (
    "production" if _raw_environment in ("production", "prod") else _raw_environment
)
TRUST_PROXY = os.getenv("TRUST_PROXY", "false").strip().lower() in ("1", "true", "yes")

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "nexagear_db")


def _parse_int(name: str, default: str, minimum: int, maximum: int) -> int:
    raw = os.getenv(name, default).strip()
    try:
        value = int(raw)
    except ValueError:
        raise RuntimeError(f"{name} must be a number") from None
    if not minimum <= value <= maximum:
        raise RuntimeError(f"{name} must be between {minimum} and {maximum}")
    return value


DB_PORT = _parse_int("DB_PORT", "3306", 1, 65535)

JWT_SECRET = os.getenv("JWT_SECRET", "")
if (
    not JWT_SECRET
    or JWT_SECRET == "change_this_to_a_long_random_secret_key"
    or len(JWT_SECRET) < 32
    or len(set(JWT_SECRET)) < 8
):
    raise RuntimeError("JWT_SECRET must be set to a long random value in the .env file")
JWT_EXPIRE_MINUTES = _parse_int("JWT_EXPIRE_MINUTES", "1440", 1, 43200)


def _parse_cors_origins() -> list[str]:
    origins = []
    for raw in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","):
        origin = raw.strip().rstrip("/")
        if not origin:
            continue
        if origin == "*":
            raise RuntimeError("CORS_ORIGINS must list exact origins, not *")
        parts = urlsplit(origin)
        if parts.scheme not in ("http", "https") or not parts.netloc or parts.path:
            raise RuntimeError("CORS_ORIGINS must contain valid origins")
        origins.append(origin)
    if not origins:
        raise RuntimeError("CORS_ORIGINS must contain at least one origin")
    return origins


CORS_ORIGINS = _parse_cors_origins()

DATABASE_URL = (
    f"mysql+pymysql://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
)
