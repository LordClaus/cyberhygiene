# Схеми валідації для автентифікації.
#
# БЕЗПЕКА: Pydantic Schema-first підхід гарантує:
# - Валідацію ВСІХ вхідних даних до потрапляння в бізнес-логіку
# - Автоматичний захист від injection через типізацію
# - Чітке розмежування: вхідні дані ≠ дані БД ≠ відповідь API

import re
from pydantic import BaseModel, EmailStr, field_validator, Field
from typing import Optional
from backend.models.user import UserRole


# ── Реєстрація ───────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    """Схема реєстрації нового користувача."""
    email: EmailStr          # Pydantic автоматично валідує формат email
    username: str = Field(
        min_length=3, max_length=50,
        pattern=r'^[a-zA-Z0-9_-]+$',  # Лише безпечні символи для username
        description="Лише букви, цифри, _ та -"
    )
    full_name: str = Field(min_length=2, max_length=100)
    company_name: Optional[str] = Field(None, max_length=200)
    password: str = Field(min_length=8, max_length=128)
    password_confirm: str

    @field_validator('password')
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        """
        Валідація паролю на бекенді (додатковий рівень після фронтенду).
        БЕЗПЕКА: Ніколи не покладайтесь лише на клієнтську валідацію!
        """
        if len(v) < 8:
            raise ValueError("Пароль має містити щонайменше 8 символів")
        if not re.search(r'[A-Z]', v):
            raise ValueError("Пароль має містити хоча б одну велику літеру")
        if not re.search(r'[a-z]', v):
            raise ValueError("Пароль має містити хоча б одну малу літеру")
        if not re.search(r'\d', v):
            raise ValueError("Пароль має містити хоча б одну цифру")
        return v

    @field_validator('password_confirm')
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        """Паролі мають збігатися."""
        if 'password' in info.data and v != info.data['password']:
            raise ValueError("Паролі не збігаються")
        return v

    @field_validator('username')
    @classmethod
    def sanitize_username(cls, v: str) -> str:
        """
        ЗАХИСТ ВІД XSS/Injection: додаткова санітизація username.
        Хоча pattern вже обмежує символи, явна перевірка надійніша.
        """
        dangerous_patterns = ['<', '>', '"', "'", ';', '--', 'script']
        v_lower = v.lower()
        for pattern in dangerous_patterns:
            if pattern in v_lower:
                raise ValueError(f"Недозволені символи в username")
        return v.strip()


class UserLogin(BaseModel):
    """Схема входу в систему."""
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    class Config:
        # БЕЗПЕКА: При логуванні запитів email маскується
        json_schema_extra = {
            "example": {
                "email": "user@company.ua",
                "password": "SecurePass123!"
            }
        }


# ── Відповіді API ─────────────────────────────────────────────────────────

class TokenResponse(BaseModel):
    """JWT токени у відповіді на успішний логін."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # Секунди до закінчення


class UserResponse(BaseModel):
    """
    Публічні дані користувача для відповіді API.
    
    БЕЗПЕКА: НІКОЛИ не включаємо password_hash, failed_login_attempts
    та інші чутливі поля у відповідь клієнту!
    """
    id: int
    email: str
    username: str
    full_name: Optional[str]
    company_name: Optional[str]
    role: UserRole
    is_verified: bool

    class Config:
        from_attributes = True  # Дозволяє створення з ORM моделі


class AuthResponse(BaseModel):
    """Повна відповідь на успішну автентифікацію."""
    user: UserResponse
    tokens: TokenResponse
    message: str = "Успішна автентифікація"