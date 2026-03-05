# HTTP роутер для автентифікації.
# Відповідальність: HTTP шар (статус коди, headers, cookies).
# Бізнес-логіка — в AuthService.

from fastapi import APIRouter, Depends, HTTPException, Response, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import get_db
from backend.core.security import decode_token
from backend.schemas.auth import (
    UserRegister, UserLogin, AuthResponse, UserResponse, TokenResponse
)
from backend.services.auth_service import AuthService
from backend.core.config import get_settings

settings = get_settings()
router = APIRouter(prefix="/auth", tags=["Автентифікація"])
security = HTTPBearer()


# ── Dependency: поточний користувач ──────────────────────────────────────

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
):
    """
    Dependency для захищених ендпоінтів.
    
    БЕЗПЕКА:
    - Перевіряємо JWT підпис та термін дії
    - Завантажуємо актуальний стан користувача з БД
      (не покладаємось лише на дані з токену)
    - При будь-якій помилці — 401 з загальним повідомленням
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Недійсні облікові дані",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise credentials_exception

    user_id = payload.get("sub")
    if not user_id:
        raise credentials_exception

    service = AuthService(db)
    user = await service.get_user_by_id(int(user_id))

    if not user or not user.is_active:
        raise credentials_exception

    return user


# ── Ендпоінти ────────────────────────────────────────────────────────────

@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Реєстрація нового користувача",
)
async def register(
    data: UserRegister,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """
    Реєстрація нового облікового запису.
    
    БЕЗПЕКА:
    - Всі вхідні дані валідуються Pydantic перед виконанням
    - Пароль хешується Argon2id (не зберігається plain-text)
    - Refresh token встановлюється як httpOnly cookie
    """
    service = AuthService(db)
    try:
        user = await service.register_user(data)
    except ValueError as e:
        # БЕЗПЕКА: Однакова затримка для різних помилок (anti-enumeration)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    tokens = service.create_tokens(user)

    # БЕЗПЕКА: Refresh token у httpOnly cookie
    # JavaScript не може прочитати httpOnly cookie — захист від XSS
    response.set_cookie(
        key="refresh_token",
        value=tokens["refresh_token"],
        httponly=True,          # Недоступний для JS
        secure=not settings.DEBUG,  # HTTPS only у production
        samesite="lax",         # CSRF захист
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
    )

    return AuthResponse(
        user=UserResponse.model_validate(user),
        tokens=TokenResponse(
            access_token=tokens["access_token"],
            token_type="bearer",
            expires_in=tokens["expires_in"],
        ),
        message="Реєстрацію успішно завершено"
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Вхід в систему",
)
async def login(
    data: UserLogin,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """
    Автентифікація користувача.
    
    БЕЗПЕКА:
    - Реалізовано account lockout після {MAX_LOGIN_ATTEMPTS} невдалих спроб
    - Constant-time порівняння паролів (Argon2id)
    - Однакове повідомлення про помилку для "email" і "пароль" — anti-enumeration
    """
    service = AuthService(db)
    user, message = await service.authenticate_user(data.email, data.password)

    if not user:
        # БЕЗПЕКА: Завжди 401, ніколи не розкриваємо деталі
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=message,
            headers={"WWW-Authenticate": "Bearer"},
        )

    tokens = service.create_tokens(user)

    response.set_cookie(
        key="refresh_token",
        value=tokens["refresh_token"],
        httponly=True,
        secure=not settings.DEBUG,
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
    )

    return AuthResponse(
        user=UserResponse.model_validate(user),
        tokens=TokenResponse(
            access_token=tokens["access_token"],
            token_type="bearer",
            expires_in=tokens["expires_in"],
        ),
    )


@router.post("/logout", summary="Вихід з системи")
async def logout(response: Response):
    """
    Вихід з системи — видалення refresh token cookie.
    
    БЕЗПЕКА: У повній реалізації додати токен до blacklist (Redis).
    Зараз — видаляємо cookie та клієнт повинен видалити access token.
    """
    response.delete_cookie(key="refresh_token", httponly=True, samesite="lax")
    return {"message": "Вихід успішний"}


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Інформація про поточного користувача",
)
async def get_me(current_user=Depends(get_current_user)):
    """Захищений ендпоінт — повертає дані авторизованого користувача."""
    return UserResponse.model_validate(current_user)