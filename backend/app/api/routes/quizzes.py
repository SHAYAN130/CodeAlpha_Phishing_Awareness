from __future__ import annotations

import random

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db import get_db
from app.dependencies import get_current_user, require_csrf
from app.models import ActivityLog, Quiz, QuizAnswer, QuizAttempt, QuizOption, QuizQuestion, User
from app.schemas import (
    QuizAnswerFeedback,
    QuizOptionRead,
    QuizQuestionRead,
    QuizRead,
    QuizSubmission,
    QuizSubmissionResult,
)

router = APIRouter(prefix="/quizzes", tags=["quizzes"])


def _read_quiz(quiz: Quiz) -> QuizRead:
    return QuizRead(
        id=quiz.id,
        slug=quiz.slug,
        title=quiz.title,
        description=quiz.description,
        difficulty=quiz.difficulty,
        pass_percent=quiz.pass_percent,
        question_count=len(quiz.questions),
    )


@router.get("", response_model=list[QuizRead])
def list_quizzes(db: Session = Depends(get_db)) -> list[QuizRead]:
    quizzes = db.scalars(
        select(Quiz).options(selectinload(Quiz.questions)).where(Quiz.is_published.is_(True)).order_by(Quiz.id)
    ).all()
    return [_read_quiz(quiz) for quiz in quizzes]


@router.get("/attempts")
def quiz_attempts(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    attempts = db.scalars(
        select(QuizAttempt)
        .options(selectinload(QuizAttempt.quiz))
        .where(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.completed_at.desc())
        .limit(100)
    ).all()
    return [
        {
            "id": attempt.id,
            "quiz_id": attempt.quiz_id,
            "quiz_title": attempt.quiz.title,
            "score": attempt.score,
            "total_questions": attempt.total_questions,
            "percent": round(attempt.score * 100 / attempt.total_questions) if attempt.total_questions else 0,
            "completed_at": attempt.completed_at,
        }
        for attempt in attempts
    ]


@router.get("/{quiz_id}", response_model=QuizRead)
def get_quiz(quiz_id: int, db: Session = Depends(get_db)) -> QuizRead:
    quiz = db.scalar(
        select(Quiz).options(selectinload(Quiz.questions)).where(Quiz.id == quiz_id, Quiz.is_published.is_(True))
    )
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    return _read_quiz(quiz)


@router.get("/{quiz_id}/questions", response_model=list[QuizQuestionRead])
def get_quiz_questions(
    quiz_id: int,
    randomize: bool = False,
    db: Session = Depends(get_db),
) -> list[QuizQuestionRead]:
    quiz = db.scalar(
        select(Quiz).options(selectinload(Quiz.questions).selectinload(QuizQuestion.options)).where(
            Quiz.id == quiz_id, Quiz.is_published.is_(True)
        )
    )
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    questions = sorted(quiz.questions, key=lambda question: question.position)
    if randomize:
        random.SystemRandom().shuffle(questions)
    return [
        QuizQuestionRead(
            id=question.id,
            prompt=question.prompt,
            position=index,
            options=[
                QuizOptionRead(id=option.id, text=option.text, position=option.position)
                for option in sorted(question.options, key=lambda option: option.position)
            ],
        )
        for index, question in enumerate(questions, start=1)
    ]


@router.post("/{quiz_id}/submit", response_model=QuizSubmissionResult, status_code=201, dependencies=[Depends(require_csrf)])
def submit_quiz(
    quiz_id: int,
    payload: QuizSubmission,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuizSubmissionResult:
    quiz = db.scalar(
        select(Quiz).options(selectinload(Quiz.questions).selectinload(QuizQuestion.options)).where(
            Quiz.id == quiz_id, Quiz.is_published.is_(True)
        )
    )
    if quiz is None:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    questions = {question.id: question for question in quiz.questions}
    submitted = {answer.question_id: answer.option_id for answer in payload.answers}
    if len(submitted) != len(payload.answers) or set(submitted) != set(questions):
        raise HTTPException(status_code=422, detail="Submit exactly one answer for every quiz question.")

    feedback: list[QuizAnswerFeedback] = []
    correct_count = 0
    attempt = QuizAttempt(
        user_id=user.id,
        quiz_id=quiz.id,
        score=0,
        total_questions=len(questions),
    )
    db.add(attempt)
    db.flush()
    for question_id, question in questions.items():
        options = {option.id: option for option in question.options}
        selected_id = submitted[question_id]
        selected = options.get(selected_id)
        correct_options = [option for option in question.options if option.is_correct]
        if selected is None or len(correct_options) != 1:
            db.rollback()
            raise HTTPException(status_code=422, detail="An answer option is invalid or quiz content is incomplete.")
        correct_option = correct_options[0]
        is_correct = selected.id == correct_option.id
        correct_count += int(is_correct)
        db.add(
            QuizAnswer(
                attempt_id=attempt.id,
                question_id=question.id,
                selected_option_id=selected.id,
                is_correct=is_correct,
            )
        )
        feedback.append(
            QuizAnswerFeedback(
                question_id=question.id,
                selected_option_id=selected.id,
                correct_option_id=correct_option.id,
                correct=is_correct,
                explanation=question.explanation,
            )
        )
    attempt.score = correct_count
    percent = round(correct_count * 100 / len(questions)) if questions else 0
    db.add(ActivityLog(user_id=user.id, event_type="quiz.completed", details={"quiz_id": quiz.id, "score": correct_count}))
    db.commit()
    return QuizSubmissionResult(
        attempt_id=attempt.id,
        score=correct_count,
        total_questions=len(questions),
        percent=percent,
        passed=percent >= quiz.pass_percent,
        answers=feedback,
    )


@router.get("/{quiz_id}/results")
def quiz_results(
    quiz_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    attempts = db.scalars(
        select(QuizAttempt)
        .options(selectinload(QuizAttempt.quiz))
        .where(QuizAttempt.quiz_id == quiz_id, QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.completed_at.desc())
        .limit(100)
    ).all()
    return [
        {
            "id": attempt.id,
            "score": attempt.score,
            "total_questions": attempt.total_questions,
            "completed_at": attempt.completed_at,
        }
        for attempt in attempts
    ]


@router.post("/{quiz_id}/retake", status_code=200)
def retake_quiz(quiz_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict[str, int | str]:
    quiz_exists = db.scalar(select(Quiz.id).where(Quiz.id == quiz_id, Quiz.is_published.is_(True)))
    if quiz_exists is None:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    attempt_count = db.scalar(
        select(func.count(QuizAttempt.id)).where(QuizAttempt.user_id == user.id, QuizAttempt.quiz_id == quiz_id)
    )
    return {"quiz_id": quiz_id, "attempt_count": attempt_count or 0, "message": "Quiz is ready for another attempt."}
