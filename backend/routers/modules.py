# Роутер для навчальних модулів, тестів та аналізу паролів.

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from backend.core.database import get_db
from backend.core.security import analyze_password_strength
from backend.models.module import LearningModule, QuizQuestion
from backend.models.progress import UserProgress, TestResult
from backend.models.user import User
from backend.schemas.modules import (
    ModuleResponse, ModuleDetailResponse, TestSubmission,
    TestResultResponse, PasswordAnalysisRequest, ProgressResponse
)
from backend.routers.auth import get_current_user

router = APIRouter(prefix="/modules", tags=["Навчальні модулі"])


# ── Модулі ────────────────────────────────────────────────────────────────

@router.get("/", response_model=List[ModuleResponse])
async def list_modules(
    category: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Список всіх опублікованих навчальних модулів."""
    query = select(LearningModule).where(LearningModule.is_published == True)
    if category:
        query = query.where(LearningModule.category == category)
    query = query.order_by(LearningModule.order_index)

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{slug}", response_model=ModuleDetailResponse)
async def get_module(
    slug: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Детальна інформація про модуль з питаннями тесту.
    
    БЕЗПЕКА: QuizQuestionResponse НЕ включає correct_ids.
    Правильні відповіді перевіряються лише при submit (/test/submit).
    """
    result = await db.execute(
        select(LearningModule).where(
            and_(LearningModule.slug == slug, LearningModule.is_published == True)
        )
    )
    module = result.scalar_one_or_none()
    if not module:
        raise HTTPException(status_code=404, detail="Модуль не знайдено")

    # Оновлення прогресу: якщо "not_started" → "in_progress"
    prog_result = await db.execute(
        select(UserProgress).where(
            and_(
                UserProgress.user_id == current_user.id,
                UserProgress.module_id == module.id,
            )
        )
    )
    progress = prog_result.scalar_one_or_none()
    if not progress:
        progress = UserProgress(
            user_id=current_user.id,
            module_id=module.id,
            status="in_progress",
            progress_pct=10.0,
        )
        db.add(progress)
    elif progress.status == "not_started":
        progress.status = "in_progress"
        progress.progress_pct = 10.0

    await db.flush()
    return module


# ── Тестування ────────────────────────────────────────────────────────────

@router.post("/test/submit", response_model=TestResultResponse)
async def submit_test(
    submission: TestSubmission,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Перевірка відповідей тесту та збереження результату.
    
    БЕЗПЕКА:
    - Правильні відповіді отримуємо З БАЗИ ДАНИХ, не від клієнта
    - Клієнт не може надіслати "я відповів правильно" — все перевіряється серверно
    - Зберігаємо детальні відповіді для аналізу прогалин у знаннях
    """
    # Завантаження питань з ПРАВИЛЬНИМИ відповідями (з БД)
    questions_result = await db.execute(
        select(QuizQuestion).where(
            QuizQuestion.module_id == submission.module_id
        )
    )
    questions = {q.id: q for q in questions_result.scalars().all()}

    if not questions:
        raise HTTPException(status_code=404, detail="Модуль або питання не знайдено")

    # Підрахунок результатів
    total_points = sum(q.points for q in questions.values())
    earned_points = 0
    answers_detail = []

    for answer in submission.answers:
        q_id = answer.get("question_id")
        selected = set(answer.get("selected", []))
        question = questions.get(q_id)

        if not question:
            continue

        correct = set(question.correct_ids)
        is_correct = selected == correct

        if is_correct:
            earned_points += question.points

        answers_detail.append({
            "question_id": q_id,
            "selected": list(selected),
            "correct": list(correct),
            "is_correct": is_correct,
            "explanation": question.explanation,
        })

    score_pct = (earned_points / total_points * 100) if total_points > 0 else 0
    passed = score_pct >= 70  # Прохідний бал — 70%

    # Номер спроби
    attempts_result = await db.execute(
        select(TestResult).where(
            and_(
                TestResult.user_id == current_user.id,
                TestResult.module_id == submission.module_id,
            )
        )
    )
    attempt_num = len(attempts_result.scalars().all()) + 1

    # Зберігаємо результат
    test_result = TestResult(
        user_id=current_user.id,
        module_id=submission.module_id,
        score=round(score_pct, 1),
        max_score=total_points,
        earned_score=earned_points,
        passed=passed,
        attempt_num=attempt_num,
        time_spent_sec=submission.time_spent_sec,
        answers_json=answers_detail,
        feedback=_generate_feedback(score_pct, passed),
    )
    db.add(test_result)

    # Оновлення прогресу модуля
    prog_result = await db.execute(
        select(UserProgress).where(
            and_(
                UserProgress.user_id == current_user.id,
                UserProgress.module_id == submission.module_id,
            )
        )
    )
    progress = prog_result.scalar_one_or_none()
    if progress and passed:
        from datetime import datetime, timezone
        progress.status = "completed"
        progress.progress_pct = 100.0
        progress.completed_at = datetime.now(timezone.utc).isoformat()

    await db.flush()

    return TestResultResponse(
        id=test_result.id,
        module_id=submission.module_id,
        score=test_result.score,
        max_score=total_points,
        earned_score=earned_points,
        passed=passed,
        attempt_num=attempt_num,
        time_spent_sec=submission.time_spent_sec,
        feedback=test_result.feedback,
        answers_detail=answers_detail,
    )


def _generate_feedback(score: float, passed: bool) -> str:
    """Персоналізований фідбек на основі результату."""
    if score >= 90:
        return "Чудово! Ви демонструєте відмінне розуміння теми кібербезпеки."
    elif score >= 70:
        return "Добрий результат! Рекомендуємо повторити кілька концепцій для закріплення."
    elif score >= 50:
        return "Непогано, але є над чим попрацювати. Перечитайте матеріал модуля."
    else:
        return "Рекомендуємо уважно вивчити матеріал модуля та пройти тест повторно."


# ── Аналіз паролів ────────────────────────────────────────────────────────

@router.post("/tools/password-check")
async def check_password(data: PasswordAnalysisRequest):
    """
    Аналіз стійкості паролю.
    
    БЕЗПЕКА ПРИВАТНОСТІ:
    - Ендпоінт НЕ вимагає автентифікації — доступний публічно
    - Пароль НІКОЛИ не зберігається — лише метрики аналізу
    - У production рекомендується додати rate limiting
    """
    analysis = analyze_password_strength(data.password)

    # ВАЖЛИВО: НЕ повертаємо сам пароль у відповіді!
    return {
        "score": analysis["score"],
        "strength": analysis["strength"],
        "entropy_bits": analysis["entropy"],
        "length": analysis["length"],
        "checks": {
            "has_uppercase": analysis["has_upper"],
            "has_lowercase": analysis["has_lower"],
            "has_digits": analysis["has_digits"],
            "has_special": analysis["has_special"],
            "is_common_password": analysis["is_common"],
        },
        "suggestions": analysis["suggestions"],
    }


# ── Прогрес ────────────────────────────────────────────────────────────────

@router.get("/progress/all", response_model=List[ProgressResponse])
async def get_my_progress(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Прогрес поточного користувача по всіх модулях."""
    result = await db.execute(
        select(UserProgress).where(UserProgress.user_id == current_user.id)
    )
    return result.scalars().all()