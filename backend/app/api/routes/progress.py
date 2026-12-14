from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import get_current_user
from app.models import ActivityLog, Lesson, LessonProgress, QuizAttempt, User

router = APIRouter(prefix="/progress", tags=["progress"])


@router.get("")
def progress_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, object]:
    lesson_total = db.scalar(select(func.count(Lesson.id)).where(Lesson.is_published.is_(True))) or 0
    completed = db.scalar(select(func.count(LessonProgress.id)).where(LessonProgress.user_id == user.id)) or 0
    attempt_count = db.scalar(select(func.count(QuizAttempt.id)).where(QuizAttempt.user_id == user.id)) or 0
    attempts = db.scalars(
        select(QuizAttempt)
        .where(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.completed_at.desc())
        .limit(100)
    ).all()
    return {
        "lessons_completed": completed,
        "lessons_available": lesson_total,
        "lesson_percent": round(completed * 100 / lesson_total) if lesson_total else 0,
        "quiz_attempts": attempt_count,
        "quiz_average_percent": round(
            sum((attempt.score / attempt.total_questions) * 100 for attempt in attempts if attempt.total_questions)
            / max(sum(bool(attempt.total_questions) for attempt in attempts), 1)
        ) if attempts else 0,
        "recent_quiz_attempts": [
            {
                "id": attempt.id,
                "quiz_id": attempt.quiz_id,
                "score": attempt.score,
                "total_questions": attempt.total_questions,
                "completed_at": attempt.completed_at,
            }
            for attempt in attempts[:10]
        ],
    }


@router.get("/overview")
def progress_overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, object]:
    return progress_summary(user=user, db=db)


@router.get("/quiz-history")
def progress_quiz_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict[str, object]]:
    attempts = db.scalars(
        select(QuizAttempt)
        .where(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.completed_at.desc())
        .limit(100)
    ).all()
    return [
        {
            "id": item.id,
            "quiz_id": item.quiz_id,
            "score": item.score,
            "total_questions": item.total_questions,
            "completed_at": item.completed_at,
        }
        for item in attempts
    ]


@router.get("/charts")
def progress_charts(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict[str, object]]:
    start = datetime.now(timezone.utc).date() - timedelta(days=6)
    rows = db.execute(
        select(func.date(ActivityLog.created_at), ActivityLog.event_type, func.count(ActivityLog.id))
        .where(ActivityLog.user_id == user.id, ActivityLog.created_at >= start)
        .group_by(func.date(ActivityLog.created_at), ActivityLog.event_type)
    ).all()
    by_day: dict[str, dict[str, int]] = {}
    for day, event_type, count in rows:
        key = str(day)
        by_day.setdefault(key, {})[event_type] = count
    return [{"date": date, "events": values} for date, values in sorted(by_day.items())]


@router.get("/dashboard")
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, object]:
    summary = progress_summary(user=user, db=db)
    activities = db.scalars(
        select(ActivityLog)
        .where(ActivityLog.user_id == user.id)
        .order_by(ActivityLog.created_at.desc())
        .limit(10)
    ).all()
    done_ids = select(LessonProgress.lesson_id).where(LessonProgress.user_id == user.id)
    recommendations = db.scalars(
        select(Lesson)
        .where(Lesson.is_published.is_(True), Lesson.id.not_in(done_ids))
        .order_by(Lesson.id)
        .limit(5)
    ).all()
    return {
        **summary,
        "recent_activity": [
            {"event_type": row.event_type, "details": row.details, "created_at": row.created_at}
            for row in activities
        ],
        "recommended_lessons": [
            {"id": lesson.id, "slug": lesson.slug, "title": lesson.title, "summary": lesson.summary}
            for lesson in recommendations
        ],
    }
