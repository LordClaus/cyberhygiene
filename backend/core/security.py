# Модуль безпеки: хешування паролів, JWT токени, валідація.
#
# АРХІТЕКТУРНЕ РІШЕННЯ: Весь security-критичний код в одному місці —
# легше аудитувати та оновлювати при виявленні вразливостей.

import math
import re
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHashError
from jose import JWTError, jwt
from passlib.context import CryptContext

from .config import get_settings

settings = get_settings()

# ── Argon2id Конфігурація ────────────────────────────────────────────────
# БЕЗПЕКА: Кожен екземпляр PasswordHasher має власні параметри.
# Не використовуємо глобальні дефолти — явне краще неявного.
ph = PasswordHasher(
    memory_cost=settings.ARGON2_MEMORY_COST,   # 64 MB RAM
    time_cost=settings.ARGON2_TIME_COST,        # 3 ітерації
    parallelism=settings.ARGON2_PARALLELISM,    # 4 потоки
    hash_len=32,                                # 256-bit хеш
    salt_len=16,                                # 128-bit сіль (автогенерація)
)


# ════════════════════════════════════════════════════════════════════════
#  УПРАВЛІННЯ ПАРОЛЯМИ
# ════════════════════════════════════════════════════════════════════════

def hash_password(plain_password: str) -> str:
    """
    Хешування паролю за допомогою Argon2id.
    
    БЕЗПЕКА:
    - Argon2id автоматично генерує унікальну сіль для кожного паролю
    - Це робить rainbow table атаки практично неможливими
    - Хеш містить всі параметри у собі — самодокументований формат
    
    Повертає рядок виду: $argon2id$v=19$m=65536,t=3,p=4$<base64-salt>$<base64-hash>
    """
    return ph.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Перевірка паролю з constant-time порівнянням.
    
    БЕЗПЕКА:
    - Argon2 використовує constant-time порівняння — захист від timing attacks
    - При timing attack зловмисник вимірює час відповіді для визначення хешу
    - Constant-time: час виконання НЕ залежить від правильності паролю
    - Повертаємо False (не Exception) — не розкриваємо деталі помилки клієнту
    """
    try:
        return ph.verify(hashed_password, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def check_password_rehash_needed(hashed_password: str) -> bool:
    """
    Перевіряє чи потрібно перехешувати пароль (при оновленні параметрів Argon2).
    
    БЕЗПЕКА: При підвищенні security параметрів (наприклад, memory_cost),
    існуючі паролі автоматично перехешуються при наступному вході.
    Це дозволяє поступово підвищувати захист без примусового скидання.
    """
    return ph.check_needs_rehash(hashed_password)


# ════════════════════════════════════════════════════════════════════════
#  JWT ТОКЕНИ
# ════════════════════════════════════════════════════════════════════════

def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    Створення короткоживучого JWT access token.
    
    БЕЗПЕКА JWT:
    - Підписуємо алгоритмом HS256 (HMAC-SHA256) — симетричний підпис
    - Для production з мікросервісами рекомендується RS256 (асиметричний)
    - Включаємо 'exp' клейм — токен автоматично інвалідується
    - Включаємо 'iat' (issued at) — для аудиту
    - НЕ включаємо чутливі дані (пароль, повний email) у payload
    """
    to_encode = data.copy()
    now = datetime.now(timezone.utc)

    expire = now + (
        expires_delta or
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )

    to_encode.update({
        "exp": expire,
        "iat": now,
        "type": "access",
    })

    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(user_id: int) -> str:
    """
    Refresh token — довгоживучий токен для оновлення access token.
    
    БЕЗПЕКА:
    - Зберігається у httpOnly cookie (недоступний JavaScript — захист від XSS)
    - При logout — інвалідується на сервері (якщо є blacklist у Redis)
    - Окремий тип ('refresh') — запобігає використанню замість access token
    """
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    return jwt.encode(
        {"sub": str(user_id), "exp": expire, "type": "refresh"},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Декодування та валідація JWT токену.
    
    БЕЗПЕКА:
    - jose автоматично перевіряє підпис та термін дії
    - При будь-якій помилці повертаємо None (не деталі помилки)
    - Не розкриваємо клієнту причину відхилення токену
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None


# ════════════════════════════════════════════════════════════════════════
#  АНАЛІЗ СТІЙКОСТІ ПАРОЛІВ
# ════════════════════════════════════════════════════════════════════════

# Топ-50 найпоширеніших паролів (з HaveIBeenPwned / SecLists)
# У production завантажуйте повний список з файлу
COMMON_PASSWORDS = {
    "password", "123456", "password1", "12345678", "qwerty",
    "abc123", "monkey", "1234567", "letmein", "trustno1",
    "dragon", "baseball", "iloveyou", "master", "sunshine",
    "ashley", "bailey", "passw0rd", "shadow", "123123",
    "654321", "superman", "qazwsx", "michael", "football",
    "password123", "admin", "welcome", "login", "pass",
    "qwerty123", "1q2w3e4r", "test", "hello", "admin123",
}


def calculate_password_entropy(password: str) -> float:
    """
    Обчислення ентропії паролю в бітах.
    
    ФОРМУЛА: H = L × log2(N)
    де L = довжина паролю, N = розмір алфавіту
    
    Рекомендована мінімальна ентропія (NIST SP 800-63B):
    - 35+ бітів: прийнятно для низького ризику
    - 50+ бітів: рекомендовано
    - 70+ бітів: сильний пароль
    """
    charset_size = 0
    if re.search(r'[a-z]', password):        charset_size += 26
    if re.search(r'[A-Z]', password):        charset_size += 26
    if re.search(r'\d', password):           charset_size += 10
    if re.search(r'[!@#$%^&*(),.?":{}|<>_\-+=\[\]\\;\'`~/]', password):
                                              charset_size += 32
    if charset_size == 0:
        return 0.0
    return len(password) * math.log2(charset_size)


def analyze_password_strength(password: str) -> Dict[str, Any]:
    """
    Комплексний аналіз паролю для інтерактивного компонента.
    
    Повертає детальний звіт для відображення у PasswordChecker компоненті.
    
    БЕЗПЕКА: Ця функція викликається на БЕКЕНДІ — пароль не зберігається,
    лише метрики. Фронтенд також має свій аналіз для UX (без відправки на сервер).
    """
    if not password:
        return {"score": 0, "strength": "empty", "entropy": 0, "suggestions": []}

    entropy = calculate_password_entropy(password)
    length = len(password)

    has_upper   = bool(re.search(r'[A-Z]', password))
    has_lower   = bool(re.search(r'[a-z]', password))
    has_digits  = bool(re.search(r'\d', password))
    has_special = bool(re.search(r'[!@#$%^&*(),.?":{}|<>_\-+=\[\]\\;\'`~/]', password))
    has_common  = password.lower() in COMMON_PASSWORDS

    # Обчислення балу (0-100)
    score = 0
    if length >= 8:   score += 10
    if length >= 12:  score += 15
    if length >= 16:  score += 10
    if has_upper:     score += 10
    if has_lower:     score += 10
    if has_digits:    score += 10
    if has_special:   score += 20
    if entropy >= 50: score += 15
    if entropy >= 70: score += 10
    if has_common:    score = min(score, 20)  # Штраф за популярний пароль

    # Визначення рівня стійкості
    if score < 20 or has_common:   strength = "weak"
    elif score < 40:               strength = "fair"
    elif score < 60:               strength = "good"
    elif score < 80:               strength = "strong"
    else:                          strength = "excellent"

    # Поради для покращення (не розкриваємо конкретних вразливостей)
    suggestions = []
    if length < 12:
        suggestions.append("Використовуйте щонайменше 12 символів")
    if not has_upper:
        suggestions.append("Додайте великі літери (A-Z)")
    if not has_lower:
        suggestions.append("Додайте малі літери (a-z)")
    if not has_digits:
        suggestions.append("Додайте цифри (0-9)")
    if not has_special:
        suggestions.append("Додайте спеціальні символи (!@#$%...)")
    if has_common:
        suggestions.append("Цей пароль є у списку найпоширеніших — змініть його!")
    if entropy < 50:
        suggestions.append("Використайте парольну фразу (4+ випадкових слова)")

    return {
        "score": score,
        "strength": strength,
        "entropy": round(entropy, 1),
        "length": length,
        "has_upper": has_upper,
        "has_lower": has_lower,
        "has_digits": has_digits,
        "has_special": has_special,
        "is_common": has_common,
        "suggestions": suggestions,
    }