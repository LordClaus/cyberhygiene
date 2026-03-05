# Схеми для модулів навчання та результатів тестів.

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class QuestionOption(BaseModel):
    id: str
    text: str


class QuizQuestionResponse(BaseModel):
    """
    Питання тесту — БЕЗ правильних відповідей.
    
    БЕЗПЕКА: correct_ids НЕ включається у відповідь API.
    Перевірка відповідей відбувається виключно на бекенді.
    Клієнт отримує правильну відповідь лише після submit.
    """
    id: int
    question: str
    question_type: str
    options: List[QuestionOption]
    order_index: int
    points: int

    class Config:
        from_attributes = True


class ModuleResponse(BaseModel):
    """Навчальний модуль для відображення у списку."""
    id: int
    title: str
    slug: str
    description: str
    category: str
    difficulty: str
    duration_min: int
    icon_name: str
    is_published: bool
    order_index: int

    class Config:
        from_attributes = True


class ModuleDetailResponse(ModuleResponse):
    """Детальна інформація про модуль з контентом."""
    content: str
    metadata_json: Optional[Dict[str, Any]]
    questions: List[QuizQuestionResponse]


class TestSubmission(BaseModel):
    """Відправка відповідей на тест."""
    module_id: int
    answers: List[Dict[str, Any]] = Field(
        description="[{'question_id': 1, 'selected': ['a']}]"
    )
    time_spent_sec: int = Field(ge=0, le=7200)  # Максимум 2 години


class TestResultResponse(BaseModel):
    """Результат проходження тесту."""
    id: int
    module_id: int
    score: float
    max_score: int
    earned_score: int
    passed: bool
    attempt_num: int
    time_spent_sec: int
    feedback: Optional[str]
    answers_detail: Optional[List[Dict[str, Any]]]

    class Config:
        from_attributes = True


class PasswordAnalysisRequest(BaseModel):
    """Запит аналізу паролю."""
    password: str = Field(min_length=1, max_length=256)

    class Config:
        # БЕЗПЕКА: Явно вказуємо що цей ендпоінт не потребує авторизації
        json_schema_extra = {"example": {"password": "MySecurePass123!"}}


class ProgressResponse(BaseModel):
    """Прогрес користувача по модулю."""
    module_id: int
    status: str
    progress_pct: float
    time_spent_sec: int
    completed_at: Optional[str]

    class Config:
        from_attributes = True