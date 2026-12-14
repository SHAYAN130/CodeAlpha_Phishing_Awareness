from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import get_current_user
from app.models import (
    LessonProgress,
    QuizAttempt,
    TrainingAttempt,
    User,
    UserAchievement,
)

router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


@router.get("")
def leaderboard(
    limit: int = 20,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    safe_limit = min(max(limit, 1), 100)
    users = db.scalars(select(User).where(User.is_active.is_(True))).all()
    rows: list[dict[str, object]] = []
    for account in users:
        lessons = db.scalar(select(func.count(LessonProgress.id)).where(LessonProgress.user_id == account.id)) or 0
        quiz_attempts = db.scalars(select(QuizAttempt).where(QuizAttempt.user_id == account.id)).all()
        quiz_average = round(
            sum(attempt.score * 100 / attempt.total_questions for attempt in quiz_attempts if attempt.total_questions)
            / max(len([attempt for attempt in quiz_attempts if attempt.total_questions]), 1)
        ) if quiz_attempts else 0
        training_attempts = db.scalars(select(TrainingAttempt).where(TrainingAttempt.user_id == account.id)).all()
        training_correct = sum(1 for attempt in training_attempts if attempt.is_correct)
        achievements = db.scalar(
            select(func.count(UserAchievement.id)).where(UserAchievement.user_id == account.id)
        ) or 0
        points = lessons * 100 + round(quiz_average) * 2 + training_correct * 50 + achievements * 25
        rows.append(
            {
                "username": account.username,
                "learning_points": points,
                "completed_lessons": lessons,
                "quiz_attempts": len(quiz_attempts),
                "quiz_average_percent": quiz_average,
                "training_attempts": len(training_attempts),
                "achievements": achievements,
                "is_current_user": account.id == user.id,
            }
        )
    rows.sort(key=lambda row: (-int(row["learning_points"]), str(row["username"]).lower()))
    for rank, row in enumerate(rows[:safe_limit], start=1):
        row["rank"] = rank
    return rows[:safe_limit]
