from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import require_csrf, require_role
from app.models import (
    ActivityLog,
    AuthSession,
    Lesson,
    LessonCategory,
    LessonProgress,
    Quiz,
    QuizAttempt,
    QuizOption,
    QuizQuestion,
    Role,
    User,
)
from app.schemas import (
    AdminUserUpdate,
    CategoryCreate,
    LessonCreate,
    QuizCreate,
    QuizQuestionCreate,
    QuizQuestionUpdate,
    UserRead,
)

router = APIRouter(prefix="/admin", tags=["administrator"], dependencies=[Depends(require_role("admin"))])


@router.get("/dashboard")
def admin_dashboard(db: Session = Depends(get_db)) -> dict[str, int]:
    return {
        "users": db.scalar(select(func.count(User.id))) or 0,
        "active_users": db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0,
        "lessons": db.scalar(select(func.count(Lesson.id))) or 0,
        "published_lessons": db.scalar(select(func.count(Lesson.id)).where(Lesson.is_published.is_(True))) or 0,
        "quizzes": db.scalar(select(func.count(Quiz.id))) or 0,
        "quiz_attempts": db.scalar(select(func.count(QuizAttempt.id))) or 0,
    }


@router.get("/users", response_model=list[UserRead])
def admin_users(
    q: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[UserRead]:
    statement = select(User).order_by(User.created_at.desc()).limit(limit).offset(offset)
    if q:
        statement = statement.where(User.email.ilike(f"%{q.strip()}%") | User.username.ilike(f"%{q.strip()}%"))
    return [
        UserRead(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role_id,
            is_active=user.is_active,
            created_at=user.created_at,
        )
        for user in db.scalars(statement).all()
    ]


@router.get("/users/{user_id}", response_model=UserRead)
def admin_get_user(user_id: str, db: Session = Depends(get_db)) -> UserRead:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    return UserRead(id=user.id, username=user.username, email=user.email, role=user.role_id, is_active=user.is_active, created_at=user.created_at)


@router.put("/users/{user_id}", response_model=UserRead, dependencies=[Depends(require_csrf)])
def admin_update_user(
    user_id: str,
    payload: AdminUserUpdate,
    admin: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
) -> UserRead:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if user.role_id == "admin" and (
        changes.get("role", "admin") != "admin" or changes.get("is_active") is False
    ):
        active_admins = db.scalar(
            select(func.count(User.id)).where(User.role_id == "admin", User.is_active.is_(True))
        ) or 0
        if active_admins <= 1:
            raise HTTPException(status_code=409, detail="Cannot demote or deactivate the last active administrator.")
    if changes.get("role"):
        if user.id == admin.id and changes["role"] != "admin":
            raise HTTPException(status_code=409, detail="You cannot remove your own administrator role.")
        role = db.get(Role, changes.pop("role"))
        if role is None:
            raise HTTPException(status_code=422, detail="Requested role does not exist.")
        user.role_id = role.id
    for key, value in changes.items():
        setattr(user, key, value)
    db.add(ActivityLog(event_type="admin.user_updated", details={"target_user_id": user.id, "fields": sorted(payload.model_fields_set)}))
    db.commit()
    db.refresh(user)
    return UserRead(id=user.id, username=user.username, email=user.email, role=user.role_id, is_active=user.is_active, created_at=user.created_at)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def admin_delete_user(
    user_id: str,
    admin: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
) -> Response:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == admin.id:
        raise HTTPException(status_code=409, detail="You cannot delete your own administrator account.")
    if user.role_id == "admin":
        admin_count = db.scalar(select(func.count(User.id)).where(User.role_id == "admin", User.is_active.is_(True))) or 0
        if admin_count <= 1:
            raise HTTPException(status_code=409, detail="Cannot delete the last active administrator.")
    target_id = user.id
    db.delete(user)
    db.add(ActivityLog(user_id=None, event_type="admin.user_deleted", details={"target_user_id": target_id}))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/lessons", status_code=201, dependencies=[Depends(require_csrf)])
def admin_create_lesson(payload: LessonCreate, db: Session = Depends(get_db)) -> dict[str, object]:
    if db.get(LessonCategory, payload.category_id) is None:
        raise HTTPException(status_code=422, detail="Lesson category does not exist.")
    lesson = Lesson(**payload.model_dump())
    db.add(lesson)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="Lesson slug already exists.") from error
    db.refresh(lesson)
    return {"id": lesson.id, "slug": lesson.slug, "title": lesson.title, "is_published": lesson.is_published}


@router.post("/categories", status_code=201, dependencies=[Depends(require_csrf)])
def admin_create_category(payload: CategoryCreate, db: Session = Depends(get_db)) -> dict[str, object]:
    category = LessonCategory(slug=payload.slug, name=payload.name)
    db.add(category)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="Category slug or name already exists.") from error
    db.refresh(category)
    return {"id": category.id, "slug": category.slug, "name": category.name}


@router.put("/lessons/{lesson_id}", dependencies=[Depends(require_csrf)])
def admin_update_lesson(
    lesson_id: int,
    payload: LessonCreate,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    if db.get(LessonCategory, payload.category_id) is None:
        raise HTTPException(status_code=422, detail="Lesson category does not exist.")
    for key, value in payload.model_dump().items():
        setattr(lesson, key, value)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="Lesson slug already exists.") from error
    return {"id": lesson.id, "slug": lesson.slug, "title": lesson.title, "is_published": lesson.is_published}


@router.delete("/lessons/{lesson_id}", status_code=204, dependencies=[Depends(require_csrf)])
def admin_delete_lesson(lesson_id: int, db: Session = Depends(get_db)) -> Response:
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    progress_count = db.scalar(select(func.count(LessonProgress.id)).where(LessonProgress.lesson_id == lesson_id)) or 0
    if progress_count:
        raise HTTPException(status_code=409, detail="Lesson has learner progress; unpublish it instead of deleting it.")
    db.delete(lesson)
    db.commit()
    return Response(status_code=204)


@router.post("/quizzes", status_code=201, dependencies=[Depends(require_csrf)])
def admin_create_quiz(payload: QuizCreate, db: Session = Depends(get_db)) -> dict[str, object]:
    quiz = Quiz(**payload.model_dump())
    db.add(quiz)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="Quiz slug already exists.") from error
    db.refresh(quiz)
    return {"id": quiz.id, "slug": quiz.slug, "title": quiz.title, "is_published": quiz.is_published}


@router.post("/questions", status_code=201, dependencies=[Depends(require_csrf)])
def admin_create_question(payload: QuizQuestionCreate, db: Session = Depends(get_db)) -> dict[str, int]:
    quiz = db.get(Quiz, payload.quiz_id)
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    question = QuizQuestion(
        quiz_id=quiz.id,
        prompt=payload.prompt,
        explanation=payload.explanation,
        position=payload.position,
        options=[
            QuizOption(text=option.text, position=position, is_correct=option.is_correct)
            for position, option in enumerate(payload.options)
        ],
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return {"id": question.id, "quiz_id": question.quiz_id}


@router.put("/questions/{question_id}", dependencies=[Depends(require_csrf)])
def admin_update_question(
    question_id: int,
    payload: QuizQuestionUpdate,
    db: Session = Depends(get_db),
) -> dict[str, int]:
    question = db.get(QuizQuestion, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Quiz question not found.")
    changes = payload.model_dump(exclude_unset=True)
    options = changes.pop("options", None)
    for key, value in changes.items():
        setattr(question, key, value)
    if options is not None:
        question.options.clear()
        question.options.extend(
            QuizOption(text=option["text"], position=index, is_correct=option["is_correct"])
            for index, option in enumerate(options)
        )
    db.commit()
    return {"id": question.id, "quiz_id": question.quiz_id}


@router.delete("/questions/{question_id}", status_code=204, dependencies=[Depends(require_csrf)])
def admin_delete_question(question_id: int, db: Session = Depends(get_db)) -> Response:
    question = db.get(QuizQuestion, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Quiz question not found.")
    if question.quiz.attempts:
        raise HTTPException(status_code=409, detail="Question has existing attempts; remove it from the quiz by unpublishing instead.")
    db.delete(question)
    db.commit()
    return Response(status_code=204)


@router.get("/analytics")
def admin_analytics(db: Session = Depends(get_db)) -> dict[str, object]:
    return {
        "users_by_role": dict(db.execute(select(User.role_id, func.count(User.id)).group_by(User.role_id)).all()),
        "lesson_completions": db.scalar(select(func.count(LessonProgress.id))) or 0,
        "quiz_attempts": db.scalar(select(func.count(QuizAttempt.id))) or 0,
        "average_quiz_score": db.scalar(select(func.avg(QuizAttempt.score * 100.0 / func.nullif(QuizAttempt.total_questions, 0)))),
    }


@router.get("/activity-logs")
def admin_activity_logs(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    entries = db.scalars(select(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit)).all()
    return [
        {"id": item.id, "user_id": item.user_id, "event_type": item.event_type, "details": item.details, "created_at": item.created_at}
        for item in entries
    ]
