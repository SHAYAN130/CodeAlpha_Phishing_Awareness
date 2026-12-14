from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import get_current_user, require_csrf
from app.models import (
    Achievement,
    Certificate,
    Lesson,
    LessonProgress,
    Quiz,
    QuizAttempt,
    User,
    UserAchievement,
)
from app.schemas import AchievementRead, CertificateRead

router = APIRouter(tags=["achievements and certificates"])


def _award_eligible(user: User, db: Session) -> None:
    achievements = db.scalars(select(Achievement)).all()
    lessons_done = db.scalar(select(func.count(LessonProgress.id)).where(LessonProgress.user_id == user.id)) or 0
    quiz_attempts = db.scalar(select(func.count(QuizAttempt.id)).where(QuizAttempt.user_id == user.id)) or 0
    for achievement in achievements:
        earned = lessons_done if achievement.criterion == "lessons_completed" else quiz_attempts if achievement.criterion == "quizzes_completed" else 0
        if earned >= achievement.threshold:
            exists = db.scalar(
                select(UserAchievement.id).where(
                    UserAchievement.user_id == user.id,
                    UserAchievement.achievement_id == achievement.id,
                )
            )
            if exists is None:
                db.add(UserAchievement(user_id=user.id, achievement_id=achievement.id))
    db.commit()


@router.get("/achievements", response_model=list[AchievementRead])
def list_achievements(db: Session = Depends(get_db)) -> list[AchievementRead]:
    rows = db.scalars(select(Achievement).order_by(Achievement.id)).all()
    return [
        AchievementRead(id=row.id, slug=row.slug, name=row.name, description=row.description)
        for row in rows
    ]


@router.get("/achievements/my", response_model=list[AchievementRead])
def my_achievements(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[AchievementRead]:
    _award_eligible(user, db)
    rows = db.execute(
        select(Achievement, UserAchievement.awarded_at)
        .outerjoin(
            UserAchievement,
            (UserAchievement.achievement_id == Achievement.id) & (UserAchievement.user_id == user.id),
        )
        .order_by(Achievement.id)
    ).all()
    return [
        AchievementRead(
            id=achievement.id,
            slug=achievement.slug,
            name=achievement.name,
            description=achievement.description,
            earned=awarded_at is not None,
            awarded_at=awarded_at,
        )
        for achievement, awarded_at in rows
    ]


def _certificate_eligible(user: User, db: Session) -> bool:
    lessons_total = db.scalar(select(func.count(Lesson.id)).where(Lesson.is_published.is_(True))) or 0
    if not lessons_total:
        return False
    lessons_done = db.scalar(
        select(func.count(LessonProgress.id))
        .join(Lesson, Lesson.id == LessonProgress.lesson_id)
        .where(LessonProgress.user_id == user.id, Lesson.is_published.is_(True))
    ) or 0
    quiz_total = db.scalar(select(func.count(Quiz.id)).where(Quiz.is_published.is_(True))) or 0
    passed_quiz = db.scalar(
        select(QuizAttempt.id)
        .join(Quiz, Quiz.id == QuizAttempt.quiz_id)
        .where(
            QuizAttempt.user_id == user.id,
            Quiz.is_published.is_(True),
            QuizAttempt.total_questions > 0,
            QuizAttempt.score * 100 >= QuizAttempt.total_questions * Quiz.pass_percent,
        )
        .limit(1)
    )
    return lessons_done >= lessons_total and passed_quiz is not None and quiz_total > 0


@router.post("/certificates/issue", response_model=CertificateRead, status_code=201, dependencies=[Depends(require_csrf)])
def issue_certificate(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> CertificateRead:
    certificate = db.scalar(select(Certificate).where(Certificate.user_id == user.id))
    if certificate is not None:
        return CertificateRead(
            id=certificate.id,
            verification_id=certificate.verification_id,
            course_name=certificate.course_name,
            issued_at=certificate.issued_at,
        )
    if not _certificate_eligible(user, db):
        raise HTTPException(status_code=403, detail="Complete every published lesson and pass a published quiz to earn a certificate.")
    certificate = Certificate(
        verification_id=secrets.token_urlsafe(32),
        user_id=user.id,
        course_name="PhishAware Cybersecurity Awareness",
    )
    db.add(certificate)
    db.commit()
    db.refresh(certificate)
    return CertificateRead(
        id=certificate.id,
        verification_id=certificate.verification_id,
        course_name=certificate.course_name,
        issued_at=certificate.issued_at,
    )


@router.get("/certificates", response_model=list[CertificateRead])
def my_certificates(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[CertificateRead]:
    rows = db.scalars(select(Certificate).where(Certificate.user_id == user.id).order_by(Certificate.issued_at.desc())).all()
    return [
        CertificateRead(id=row.id, verification_id=row.verification_id, course_name=row.course_name, issued_at=row.issued_at)
        for row in rows
    ]


@router.get("/certificates/verify/{verification_id}")
def verify_certificate(verification_id: str, db: Session = Depends(get_db)) -> dict[str, object]:
    certificate = db.scalar(select(Certificate).where(Certificate.verification_id == verification_id))
    if certificate is None:
        raise HTTPException(status_code=404, detail="Certificate verification ID was not found.")
    return {
        "valid": True,
        "course_name": certificate.course_name,
        "issued_at": certificate.issued_at,
    }


@router.get("/certificates/{certificate_id}", response_model=CertificateRead)
def get_certificate(
    certificate_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CertificateRead:
    certificate = db.scalar(
        select(Certificate).where(Certificate.id == certificate_id, Certificate.user_id == user.id)
    )
    if certificate is None:
        raise HTTPException(status_code=404, detail="Certificate not found.")
    return CertificateRead(
        id=certificate.id,
        verification_id=certificate.verification_id,
        course_name=certificate.course_name,
        issued_at=certificate.issued_at,
    )


@router.get("/certificates/{certificate_id}/download")
def download_certificate(
    certificate_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    certificate = db.scalar(
        select(Certificate).where(Certificate.id == certificate_id, Certificate.user_id == user.id)
    )
    if certificate is None:
        raise HTTPException(status_code=404, detail="Certificate not found.")
    content = (
        f"PhishAware Certificate of Completion\n"
        f"Course: {certificate.course_name}\n"
        f"Recipient: {user.username}\n"
        f"Issued: {certificate.issued_at.isoformat()}\n"
        f"Verification ID: {certificate.verification_id}\n"
    )
    return PlainTextResponse(
        content,
        headers={"Content-Disposition": f'attachment; filename="phishaware-certificate-{certificate.id}.txt"'},
    )
