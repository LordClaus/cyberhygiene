# Базова конфігурація SQLAlchemy — декларативний базовий клас
# та допоміжні міксини для всіх моделей проекту.

from datetime import datetime
from sqlalchemy import Column, Integer, DateTime
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """
    Базовий клас для всіх SQLAlchemy-моделей.
    Використовуємо DeclarativeBase (SQLAlchemy 2.0+) замість
    застарілого declarative_base() для кращої типізації.
    """
    pass


class TimestampMixin:
    """
    Мікс-ін для автоматичного відстеження часу створення та оновлення.
    БЕЗПЕКА: Audit trail — ми завжди знаємо, коли запис змінено.
    Це критично для виявлення несанкціонованих змін у БД.
    """
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)