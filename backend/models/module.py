# Моделі навчальних модулів та тестів.
# Структура контенту побудована на основі SANS Security Awareness програми
# та рекомендацій ENISA для малих і середніх підприємств.

from sqlalchemy import Column, String, Text, Integer, Boolean, Float, JSON, ForeignKey
from sqlalchemy.orm import relationship
from .base import Base, TimestampMixin


class LearningModule(TimestampMixin, Base):
    """
    Навчальний модуль з кібергігієни.
    Кожен модуль охоплює окрему тему безпеки.
    """
    __tablename__ = "learning_modules"

    title        = Column(String(255), nullable=False)
    slug         = Column(String(255), unique=True, index=True, nullable=False)
    description  = Column(Text, nullable=False)
    content      = Column(Text, nullable=False)        # Markdown контент
    category     = Column(String(100), nullable=False)  # passwords, phishing, etc.
    difficulty   = Column(String(50), default="beginner")  # beginner/intermediate/advanced
    order_index  = Column(Integer, default=0)           # Порядок відображення
    is_published = Column(Boolean, default=False)
    duration_min = Column(Integer, default=10)          # Орієнтовний час (хвилини)
    icon_name    = Column(String(50), default="shield") # Lucide icon name
    
    # JSON-поле для гнучкого зберігання метаданих модуля
    # Наприклад: {"tips": [...], "references": [...], "tools": [...]}
    metadata_json = Column(JSON, nullable=True)

    # ── Відносини ────────────────────────────────────────────────────────
    questions = relationship(
        "QuizQuestion", back_populates="module",
        cascade="all, delete-orphan", order_by="QuizQuestion.order_index"
    )
    progress_records = relationship("UserProgress", back_populates="module")

    def __repr__(self) -> str:
        return f"<Module slug={self.slug} category={self.category}>"


class QuizQuestion(TimestampMixin, Base):
    """
    Питання тесту для конкретного модуля.
    Підтримує типи: single_choice, multiple_choice, true_false.
    """
    __tablename__ = "quiz_questions"

    module_id   = Column(Integer, ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False)
    question    = Column(Text, nullable=False)
    question_type = Column(String(50), default="single_choice")
    
    # БЕЗПЕКА ДАНИХ: Зберігаємо варіанти відповідей як JSON
    # Правильні відповіді НІКОЛИ не передаємо клієнту до завершення тесту
    options     = Column(JSON, nullable=False)      # [{"id": "a", "text": "..."}]
    correct_ids = Column(JSON, nullable=False)      # ["a"] — лише на бекенді!
    explanation = Column(Text, nullable=True)       # Пояснення після відповіді
    order_index = Column(Integer, default=0)
    points      = Column(Integer, default=10)       # Бали за правильну відповідь

    module = relationship("LearningModule", back_populates="questions")