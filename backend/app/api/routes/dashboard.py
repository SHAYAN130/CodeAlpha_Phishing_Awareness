from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import get_current_user
from app.models import ActivityLog, Lesson, LessonProgress, QuizAttempt, User

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _statistics(user: User, db: Session) -> dict[str, int | float]:
    lesson_total = db.scalar(select(func.count(Lesson.id)).where(Lesson.is_published.is_(True))) or 0
    completed = db.scalar(select(func.count(LessonProgress.id)).where(LessonProgress.user_id == user.id)) or 0
    attempts = db.scalar(select(func.count(QuizAttempt.id)).where(QuizAttempt.user_id == user.id)) or 0
    average = db.scalar(
        select(func.avg(QuizAttempt.score * 100.0 / func.nullif(QuizAttempt.total_questions, 0))).where(
            QuizAttempt.user_id == user.id
        )
    )
    return {
        "lessons_completed": completed,
        "lessons_available": lesson_total,
        "lesson_percent": round(completed * 100 / lesson_total) if lesson_total else 0,
        "quiz_attempts": attempts,
        "quiz_average_percent": round(average or 0),
    }


@router.get("")
def get_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, object]:
    return {
        **_statistics(user, db),
        "recent_activity": _recent_activity(user, db, 10),
        "recommended_lessons": _recommended_lessons(user, db, 5),
    }


@router.get("/statistics")
def dashboard_statistics(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, int | float]:
    return _statistics(user, db)


def _recent_activity(user: User, db: Session, limit: int) -> list[dict[str, object]]:
    entries = db.scalars(
        select(ActivityLog)
        .where(ActivityLog.user_id == user.id)
        .order_by(ActivityLog.created_at.desc())
        .limit(limit)
    ).all()
    return [
        {"event_type": row.event_type, "details": row.details, "created_at": row.created_at}
        for row in entries
    ]


@router.get("/recent-activity")
def dashboard_recent_activity(
    limit: int = 20,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    return _recent_activity(user, db, min(max(limit, 1), 100))


def _recommended_lessons(user: User, db: Session, limit: int) -> list[dict[str, object]]:
    completed_ids = select(LessonProgress.lesson_id).where(LessonProgress.user_id == user.id)
    lessons = db.scalars(
        select(Lesson)
        .where(Lesson.is_published.is_(True), Lesson.id.not_in(completed_ids))
        .order_by(Lesson.id)
        .limit(limit)
    ).all()
    recommendations: list[dict[str, object]] = []
    weak_categories: set[str] = set()
    low_attempts = db.scalars(
        select(QuizAttempt).where(
            QuizAttempt.user_id == user.id,
            QuizAttempt.total_questions > 0,
        )
    ).all()
    if low_attempts and all(
        attempt.score * 100 / attempt.total_questions < 70 for attempt in low_attempts
    ):
        weak_categories.update({"email-safety", "mobile-safety", "web-safety", "people-and-process"})
    ordered = sorted(
        lessons,
        key=lambda lesson: (
            0 if lesson.category.slug in weak_categories else 1,
            lesson.id,
        ),
    )
    for lesson in ordered:
        recommendations.append(
            {
                "id": lesson.id,
                "slug": lesson.slug,
                "title": lesson.title,
                "summary": lesson.summary,
                "reason": (
                    "Recommended to strengthen a weak awareness category."
                    if lesson.category.slug in weak_categories
                    else "Recommended because this published lesson is not completed."
                ),
            }
        )
    return recommendations[:limit]


@router.get("/recommendations")
def dashboard_recommendations(
    limit: int = 5,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    return _recommended_lessons(user, db, min(max(limit, 1), 20))
