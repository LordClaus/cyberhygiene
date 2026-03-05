# Єдина точка імпорту всіх моделей.
# Важливо для Alembic autogenerate та уникнення circular imports.

from .base import Base, TimestampMixin
from .user import User, UserRole
from .module import LearningModule, QuizQuestion
from .progress import UserProgress, TestResult, PasswordCheckLog

__all__ = [
    "Base", "TimestampMixin",
    "User", "UserRole",
    "LearningModule", "QuizQuestion",
    "UserProgress", "TestResult", "PasswordCheckLog",
]