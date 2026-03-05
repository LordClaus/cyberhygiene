# Сервіс для управління прогресом навчання користувачів.
# Відповідає за збереження, оновлення та аналітику прогресу.

from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func

from backend.models.progress import UserProgress, TestResult
from backend.models.module import LearningModule


class ProgressService:
    """Сервіс управління прогресом навчання."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_progress(self, user_id: int) -> List[UserProgress]:
        """Отримати весь прогрес користувача."""
        result = await self.db.execute(
            select(UserProgress).where(UserProgress.user_id == user_id)
        )
        return result.scalars().all()

    async def get_module_progress(
        self, user_id: int, module_id: int
    ) -> Optional[UserProgress]:
        """Отримати прогрес по конкретному модулю."""
        result = await self.db.execute(
            select(UserProgress).where(
                and_(
                    UserProgress.user_id == user_id,
                    UserProgress.module_id == module_id,
                )
            )
        )
        return result.scalar_one_or_none()

    async def start_module(self, user_id: int, module_id: int) -> UserProgress:
        """
        Починаємо або оновлюємо прогрес модуля.
        Якщо запис вже існує — не перезаписуємо.
        """
        existing = await self.get_module_progress(user_id, module_id)

        if existing:
            if existing.status == "not_started":
                existing.status = "in_progress"
                existing.progress_pct = 10.0
                await self.db.flush()
            return existing

        progress = UserProgress(
            user_id=user_id,
            module_id=module_id,
            status="in_progress",
            progress_pct=10.0,
        )
        self.db.add(progress)
        await self.db.flush()
        return progress

    async def complete_module(self, user_id: int, module_id: int) -> UserProgress:
        """Позначаємо модуль як завершений."""
        progress = await self.get_module_progress(user_id, module_id)

        if not progress:
            progress = UserProgress(user_id=user_id, module_id=module_id)
            self.db.add(progress)

        progress.status = "completed"
        progress.progress_pct = 100.0
        progress.completed_at = datetime.now(timezone.utc).isoformat()
        await self.db.flush()
        return progress

    async def update_time_spent(
        self, user_id: int, module_id: int, seconds: int
    ) -> None:
        """Оновлення витраченого часу на модуль."""
        progress = await self.get_module_progress(user_id, module_id)
        if progress:
            progress.time_spent_sec = (progress.time_spent_sec or 0) + seconds
            await self.db.flush()

    async def get_user_stats(self, user_id: int) -> Dict[str, Any]:
        """
        Загальна статистика користувача.
        Використовується для дашборду та звітів.
        """
        # Загальний прогрес
        progress_result = await self.db.execute(
            select(UserProgress).where(UserProgress.user_id == user_id)
        )
        all_progress = progress_result.scalars().all()

        # Результати тестів
        tests_result = await self.db.execute(
            select(TestResult).where(TestResult.user_id == user_id)
        )
        all_tests = tests_result.scalars().all()

        completed = [p for p in all_progress if p.status == "completed"]
        passed_tests = [t for t in all_tests if t.passed]

        avg_score = (
            sum(t.score for t in passed_tests) / len(passed_tests)
            if passed_tests else 0
        )

        return {
            "total_modules_started":   len(all_progress),
            "total_modules_completed": len(completed),
            "total_tests_taken":       len(all_tests),
            "total_tests_passed":      len(passed_tests),
            "average_score":           round(avg_score, 1),
            "total_time_spent_min":    sum(p.time_spent_sec or 0 for p in all_progress) // 60,
        }

    async def get_test_history(
        self, user_id: int, module_id: Optional[int] = None
    ) -> List[TestResult]:
        """Історія проходження тестів."""
        query = select(TestResult).where(TestResult.user_id == user_id)
        if module_id:
            query = query.where(TestResult.module_id == module_id)
        query = query.order_by(TestResult.created_at.desc())

        result = await self.db.execute(query)
        return result.scalars().all()