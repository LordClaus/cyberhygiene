# Моделі для відстеження прогресу навчання користувачів.
# Зберігаємо детальну статистику для персоналізації та звітності.

from sqlalchemy import Column, String, Integer, Boolean, Float, Text, JSON, ForeignKey
from sqlalchemy.orm import relationship
from .base import Base, TimestampMixin


class UserProgress(TimestampMixin, Base):
    """
    Прогрес користувача по конкретному навчальному модулю.
    Зберігає стан проходження та результати.
    """
    __tablename__ = "user_progress"

    user_id   = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    module_id = Column(Integer, ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False, index=True)

    status        = Column(String(50), default="not_started")
    # Статуси: not_started → in_progress → completed
    
    progress_pct  = Column(Float, default=0.0)    # 0.0 - 100.0
    time_spent_sec = Column(Integer, default=0)    # Витрачений час (секунди)
    completed_at  = Column(String(50), nullable=True)  # ISO timestamp

    user   = relationship("User", back_populates="progress_records")
    module = relationship("LearningModule", back_populates="progress_records")


class TestResult(TimestampMixin, Base):
    """
    Результат проходження тесту.
    
    АНАЛІТИКА БЕЗПЕКИ: Відстежуємо слабкі місця знань —
    які питання викликають найбільше труднощів у співробітників.
    Це допомагає менеджерам фокусувати навчання.
    """
    __tablename__ = "test_results"

    user_id   = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    module_id = Column(Integer, ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False)

    score        = Column(Float, nullable=False)    # Відсоток правильних відповідей
    max_score    = Column(Integer, nullable=False)  # Максимум балів
    earned_score = Column(Integer, nullable=False)  # Зароблені бали
    passed       = Column(Boolean, nullable=False)  # True якщо score >= passing_threshold
    attempt_num  = Column(Integer, default=1)       # Номер спроби

    # Детальні відповіді для аналізу (без правильних відповідей у plain view)
    answers_json = Column(JSON, nullable=True)
    # Формат: [{"question_id": 1, "selected": ["a"], "is_correct": true}]

    time_spent_sec = Column(Integer, default=0)
    feedback       = Column(Text, nullable=True)    # Персоналізований фідбек

    user   = relationship("User", back_populates="test_results")
    module = relationship("LearningModule")


class PasswordCheckLog(TimestampMixin, Base):
    """
    Лог перевірки паролів (АНОНІМІЗОВАНИЙ).
    
    БЕЗПЕКА ПРИВАТНОСТІ (GDPR/DSGVO):
    - Зберігаємо ЛИШЕ метрики, ніколи не зберігаємо сам пароль
    - user_id може бути NULL для анонімних перевірок
    - Дані використовуються лише для агрегованої аналітики
    """
    __tablename__ = "password_check_logs"

    user_id      = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    # ВАЖЛИВО: Жодного plain-text паролю тут немає!
    entropy_bits = Column(Float, nullable=False)    # Ентропія в бітах
    length       = Column(Integer, nullable=False)  # Довжина паролю
    strength     = Column(String(20), nullable=False)  # weak/fair/good/strong/excellent
    has_upper    = Column(Boolean, default=False)
    has_lower    = Column(Boolean, default=False)
    has_digits   = Column(Boolean, default=False)
    has_special  = Column(Boolean, default=False)
    has_common   = Column(Boolean, default=False)   # Чи є в топ-10000 паролів