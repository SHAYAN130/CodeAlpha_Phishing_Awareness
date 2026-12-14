from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.dependencies import get_current_user, get_optional_current_user, require_csrf
from app.models import ActivityLog, Lesson, LessonCategory, LessonProgress, User
from app.schemas import CategoryRead, LessonRead

router = APIRouter(tags=["lessons"])


def _lesson_read(lesson: Lesson, completed: bool = False, include_content: bool = False) -> LessonRead:
    return LessonRead(
        id=lesson.id,
        category_id=lesson.category_id,
        category=lesson.category.name,
        slug=lesson.slug,
        title=lesson.title,
        summary=lesson.summary,
        content=lesson.content if include_content else None,
        difficulty=lesson.difficulty,
        estimated_minutes=lesson.estimated_minutes,
        completed=completed,
    )


@router.get("/categories", response_model=list[CategoryRead])
def list_categories(db: Session = Depends(get_db)) -> list[CategoryRead]:
    categories = db.scalars(select(LessonCategory).order_by(LessonCategory.name)).all()
    return [CategoryRead(id=row.id, slug=row.slug, name=row.name) for row in categories]


@router.get("/lessons/search", response_model=list[LessonRead])
def search_lessons(
    q: str = Query(min_length=1, max_length=100),
    category: str | None = Query(default=None, max_length=64),
    db: Session = Depends(get_db),
) -> list[LessonRead]:
    statement = (
        select(Lesson)
        .options(joinedload(Lesson.category))
        .join(Lesson.category)
        .where(
            Lesson.is_published.is_(True),
            or_(Lesson.title.ilike(f"%{q.strip()}%"), Lesson.summary.ilike(f"%{q.strip()}%"), Lesson.content.ilike(f"%{q.strip()}%")),
        )
    )
    if category:
        statement = statement.where(LessonCategory.slug == category)
    return [_lesson_read(row) for row in db.scalars(statement.order_by(Lesson.title)).unique().all()]


@router.get("/lessons", response_model=list[LessonRead])
def list_lessons(
    category: str | None = Query(default=None, max_length=64),
    difficulty: str | None = Query(default=None, pattern="^(beginner|intermediate|advanced)$"),
    user: User | None = Depends(get_optional_current_user),
    db: Session = Depends(get_db),
) -> list[LessonRead]:
    statement = (
        select(Lesson)
        .options(joinedload(Lesson.category))
        .join(Lesson.category)
        .where(Lesson.is_published.is_(True))
    )
    if category:
        statement = statement.where(LessonCategory.slug == category)
    if difficulty:
        statement = statement.where(Lesson.difficulty == difficulty)
    rows = db.scalars(statement.order_by(Lesson.id)).unique().all()
    completed_ids: set[int] = set()
    if user:
        completed_ids = set(
            db.scalars(select(LessonProgress.lesson_id).where(LessonProgress.user_id == user.id)).all()
        )
    return [_lesson_read(row, row.id in completed_ids) for row in rows]


@router.get("/lessons/{lesson_id}", response_model=LessonRead)
def get_lesson(lesson_id: int, db: Session = Depends(get_db)) -> LessonRead:
    lesson = db.scalar(
        select(Lesson)
        .options(joinedload(Lesson.category))
        .where(Lesson.id == lesson_id, Lesson.is_published.is_(True))
    )
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    return _lesson_read(lesson, include_content=True)


@router.post("/lessons/{lesson_id}/complete", status_code=201, dependencies=[Depends(require_csrf)])
def complete_lesson(
    lesson_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    lesson_filter = Lesson.slug == lesson_id
    if lesson_id.isdecimal():
        lesson_filter = Lesson.id == int(lesson_id)
    lesson = db.scalar(select(Lesson).where(lesson_filter, Lesson.is_published.is_(True)))
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    progress = db.scalar(
        select(LessonProgress).where(LessonProgress.user_id == user.id, LessonProgress.lesson_id == lesson.id)
    )
    if progress is None:
        progress = LessonProgress(user_id=user.id, lesson_id=lesson.id)
        db.add(progress)
        db.add(ActivityLog(user_id=user.id, event_type="lesson.completed", details={"lesson_id": lesson.id}))
        db.commit()
    return {"lesson_id": lesson.id, "slug": lesson.slug, "completed": True, "completed_at": progress.completed_at}


@router.get("/progress/lessons")
def lesson_progress(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, object]:
    completed = db.execute(
        select(LessonProgress.lesson_id, Lesson.slug, LessonProgress.completed_at)
        .join(Lesson, Lesson.id == LessonProgress.lesson_id)
        .where(LessonProgress.user_id == user.id)
    ).all()
    total = db.scalar(select(func.count(Lesson.id)).where(Lesson.is_published.is_(True)))
    return {
        "completed": [
            {"lesson_id": row.lesson_id, "slug": row.slug, "completed_at": row.completed_at}
            for row in completed
        ],
        "completed_count": len(completed),
        "available_count": total or 0,
    }
