# Централізована конфігурація через змінні середовища.
#
# БЕЗПЕКА: Усі секрети (ключі, паролі БД) зберігаються у .env файлі,
# який НЕ додається до системи контролю версій (.gitignore).
# Ніколи не хардкодьте секрети у вихідний код!

from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import List


class Settings(BaseSettings):
    """
    Налаштування застосунку з валідацією через Pydantic.
    Pydantic автоматично читає змінні з .env файлу та перевіряє типи.
    """
    # ── Додаток ──────────────────────────────────────────────────────────
    APP_NAME: str = "CyberHygiene UA"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    # ── База даних ───────────────────────────────────────────────────────
    # БЕЗПЕКА: Використовуємо asyncpg для асинхронних запитів
    # Рядок підключення НЕ логується — містить пароль
    DATABASE_URL: str = "sqlite+aiosqlite:///./cyberhygiene.db"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    # ── JWT Автентифікація ───────────────────────────────────────────────
    # БЕЗПЕКА: SECRET_KEY має бути ≥ 32 байти випадкових даних
    # Генерація: python -c "import secrets; print(secrets.token_hex(32))"
    SECRET_KEY: str = "CHANGE-ME-IN-PRODUCTION-use-secrets.token_hex(32)"
    ALGORITHM: str = "HS256"
    # Access token — короткоживучий (захист від крадіжки)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    # Refresh token — довгоживучий, зберігається httpOnly cookie
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── Argon2 Налаштування хешування паролів ───────────────────────────
    # БЕЗПЕКА: Параметри відповідно до рекомендацій OWASP (2024):
    # memory_cost=65536 (64MB) — захист від GPU атак
    # time_cost=3 — кількість ітерацій
    # parallelism=4 — кількість паралельних потоків
    ARGON2_MEMORY_COST: int = 65536   # 64 MB
    ARGON2_TIME_COST: int = 3
    ARGON2_PARALLELISM: int = 4

    # ── CORS ─────────────────────────────────────────────────────────────
    # БЕЗПЕКА: Явно вказуємо дозволені origins.
    # Ніколи не використовуйте ["*"] у production!
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
    ]

    # ── Rate Limiting ────────────────────────────────────────────────────
    # Захист від брутфорсу та DDoS
    LOGIN_RATE_LIMIT: int = 5       # Спроб за хвилину
    REGISTER_RATE_LIMIT: int = 3    # Реєстрацій за годину
    MAX_LOGIN_ATTEMPTS: int = 5     # Після цього — блокування
    LOCKOUT_DURATION_MIN: int = 15  # Тривалість блокування (хвилини)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    Синглтон для налаштувань через lru_cache.
    Об'єкт створюється один раз та кешується — ефективно та безпечно.
    """
    return Settings()