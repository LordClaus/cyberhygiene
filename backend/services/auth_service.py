# Сервісний шар для автентифікації.
# Розділення відповідальності: роутери обробляють HTTP,
# сервіси — бізнес-логіку.

from datetime import datetime, timezone, timedelta
from typing import Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from backend.models.user import User, UserRole
from backend.schemas.auth import UserRegister
from backend.core.security import (
    hash_password, verify_password, check_password_rehash_needed,
    create_access_token, create_refresh_token
)
from backend.core.config import get_settings

settings = get_settings()


class AuthService:
    """Сервіс автентифікації та управління користувачами."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Пошук користувача за email."""
        result = await self.db.execute(
            select(User).where(User.email == email.lower().strip())
        )
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Пошук користувача за ID."""
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def register_user(self, data: UserRegister) -> User:
        """
        Реєстрація нового користувача.
        
        БЕЗПЕКА:
        1. Email нормалізується (lowercase) — запобігає дублікатам через регістр
        2. Пароль хешується Argon2id ПЕРЕД збереженням
        3. Plain-text пароль не логується та не зберігається
        """
        # Перевірка унікальності
        existing = await self.get_user_by_email(data.email)
        if existing:
            # БЕЗПЕКА: Однакове повідомлення для "email існує" та "username існує"
            # Запобігає user enumeration через timing/message атаки
            raise ValueError("Обліковий запис з такими даними вже існує")

        result = await self.db.execute(
            select(User).where(User.username == data.username)
        )
        if result.scalar_one_or_none():
            raise ValueError("Обліковий запис з такими даними вже існує")

        user = User(
            email=data.email.lower().strip(),
            username=data.username,
            full_name=data.full_name,
            company_name=data.company_name,
            password_hash=hash_password(data.password),  # Argon2id хешування
            role=UserRole.EMPLOYEE,
        )
        self.db.add(user)
        await self.db.flush()  # Отримуємо ID без commit
        return user

    async def authenticate_user(
        self, email: str, password: str
    ) -> Tuple[Optional[User], str]:
        """
        Автентифікація користувача.
        
        БЕЗПЕКА — Account Lockout:
        - Після {MAX_LOGIN_ATTEMPTS} невдалих спроб — блокування на {LOCKOUT_DURATION_MIN} хв
        - ОДНАКОВИЙ час відповіді для "email не знайдено" та "неправильний пароль"
          (constant-time) — захист від user enumeration через timing attacks
        
        Повертає: (User | None, повідомлення про помилку)
        """
        # БЕЗПЕКА: Нормалізація email
        user = await self.get_user_by_email(email.lower().strip())

        if not user:
            # Виконуємо dummy hash для constant-time (щоб не було timing attack)
            hash_password("dummy-constant-time-password")
            return None, "Невірні облікові дані"

        if not user.is_active:
            return None, "Акаунт деактивовано"

        # Перевірка блокування
        if user.locked_until:
            locked_dt = datetime.fromisoformat(user.locked_until)
            if datetime.now(timezone.utc) < locked_dt:
                remaining = int((locked_dt - datetime.now(timezone.utc)).total_seconds() / 60)
                return None, f"Акаунт заблоковано. Спробуйте через {remaining} хв"
            else:
                # Розблокування після закінчення часу
                user.locked_until = None
                user.failed_login_attempts = "0"

        # Перевірка паролю (Argon2id з constant-time)
        if not verify_password(password, user.password_hash):
            attempts = int(user.failed_login_attempts or "0") + 1
            user.failed_login_attempts = str(attempts)

            if attempts >= settings.MAX_LOGIN_ATTEMPTS:
                lock_until = datetime.now(timezone.utc) + timedelta(
                    minutes=settings.LOCKOUT_DURATION_MIN
                )
                user.locked_until = lock_until.isoformat()
                await self.db.flush()
                return None, f"Акаунт заблоковано на {settings.LOCKOUT_DURATION_MIN} хв"

            await self.db.flush()
            return None, "Невірні облікові дані"

        # Успішна автентифікація — скидаємо лічильник
        user.failed_login_attempts = "0"
        user.locked_until = None

        # Перехешування при оновлених параметрах Argon2
        if check_password_rehash_needed(user.password_hash):
            user.password_hash = hash_password(password)

        await self.db.flush()
        return user, "OK"

    def create_tokens(self, user: User) -> dict:
        """Створення JWT токенів для користувача."""
        access_token = create_access_token(
            data={"sub": str(user.id), "role": user.role.value}
        )
        refresh_token = create_refresh_token(user.id)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        }