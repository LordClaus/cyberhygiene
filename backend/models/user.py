# Модель користувача з безпечним зберіганням паролів.
#
# БЕЗПЕКА — ЧОМУ ARGON2id:
#   Argon2id — переможець Password Hashing Competition (2015).
#   Переваги над bcrypt/scrypt/MD5:
#   ✓ Memory-hard: атакуючий потребує багато RAM (захист від GPU/ASIC)
#   ✓ Time-hard: налаштовуваний час обчислення
#   ✓ Стійкий до side-channel атак (id = hybrid режим)
#   ✓ Рекомендований OWASP та NIST SP 800-63B

from sqlalchemy import Column, String, Boolean, Enum as SAEnum
from sqlalchemy.orm import relationship
import enum
from .base import Base, TimestampMixin


class UserRole(str, enum.Enum):
    """
    RBAC — Role-Based Access Control.
    Принцип least privilege: кожен отримує мінімально необхідні права.
    """
    EMPLOYEE = "employee"   # Звичайний співробітник
    MANAGER  = "manager"    # Менеджер — бачить прогрес команди
    ADMIN    = "admin"      # Адміністратор — повний доступ


class User(TimestampMixin, Base):
    """
    Модель користувача системи.
    
    БЕЗПЕКА:
    - password_hash: НІКОЛИ не зберігаємо plain-text паролі
    - is_active: soft-delete для збереження audit trail
    - failed_login_attempts + locked_until: захист від брутфорсу
    """
    __tablename__ = "users"

    # ── Ідентифікація ────────────────────────────────────────────────────
    email        = Column(String(255), unique=True, index=True, nullable=False)
    username     = Column(String(100), unique=True, index=True, nullable=False)
    full_name    = Column(String(255), nullable=True)
    company_name = Column(String(255), nullable=True)  # Для персоналізації

    # ── Автентифікація ───────────────────────────────────────────────────
    # БЕЗПЕКА: Формат Argon2id: $argon2id$v=19$m=65536,t=3,p=4$<salt>$<hash>
    # Salt генерується автоматично — захист від rainbow table атак
    password_hash = Column(String(512), nullable=False)
    role          = Column(SAEnum(UserRole), default=UserRole.EMPLOYEE, nullable=False)
    is_active     = Column(Boolean, default=True, nullable=False)
    is_verified   = Column(Boolean, default=False)

    # ── Захист від брутфорсу (Account Lockout Policy) ────────────────────
    # БЕЗПЕКА: NIST SP 800-63B рекомендує блокування після 5-10 спроб
    failed_login_attempts = Column(String(10), default="0")
    locked_until          = Column(String(50), nullable=True)  # ISO timestamp

    # ── Відносини ────────────────────────────────────────────────────────
    progress_records = relationship(
        "UserProgress", back_populates="user",
        cascade="all, delete-orphan", lazy="dynamic"
    )
    test_results = relationship(
        "TestResult", back_populates="user",
        cascade="all, delete-orphan", lazy="dynamic"
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email} role={self.role}>"