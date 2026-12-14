from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.models import (
    Achievement,
    Lesson,
    LessonCategory,
    Quiz,
    QuizOption,
    QuizQuestion,
    Role,
    TrainingScenario,
)


@pytest.fixture
def db_factory() -> Generator[sessionmaker[Session], None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(connection, _record) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as db:
        db.add_all([Role(id="learner", name="Learner"), Role(id="admin", name="Administrator")])
        category = LessonCategory(slug="fundamentals", name="Fundamentals")
        db.add(category)
        db.flush()
        db.add(
            Lesson(
                category_id=category.id,
                slug="phishing-basics",
                title="Phishing basics",
                summary="Recognize common warning signs.",
                content="Pause and independently verify unexpected requests.",
                difficulty="beginner",
                estimated_minutes=5,
                is_published=True,
            )
        )
        quiz = Quiz(
            slug="safe-messaging",
            title="Safe messaging",
            description="A short awareness quiz.",
            difficulty="beginner",
            pass_percent=70,
            is_published=True,
        )
        db.add(quiz)
        db.flush()
        question = QuizQuestion(
            quiz_id=quiz.id,
            prompt="What should you do with an urgent unexpected request?",
            explanation="Verify independently through a trusted channel.",
            position=0,
            options=[
                QuizOption(text="Click immediately", position=0, is_correct=False),
                QuizOption(text="Verify independently", position=1, is_correct=True),
            ],
        )
        db.add(question)
        db.add(
            TrainingScenario(
                slug="fictional-email",
                title="Fictional account alert",
                category="email-phishing",
                scenario_text="A fictional message creates urgency and asks you to use an unexpected link.",
                options=[{"text": "Use the unexpected link"}, {"text": "Check through a known app"}],
                correct_index=1,
                explanation="Use a known, trusted route to verify unexpected account notices.",
                is_published=True,
            )
        )
        db.add_all(
            [
                Achievement(
                    slug="first-lesson",
                    name="First steps",
                    description="Complete your first lesson.",
                    criterion="lessons_completed",
                    threshold=1,
                ),
                Achievement(
                    slug="first-quiz",
                    name="Knowledge check",
                    description="Complete a quiz.",
                    criterion="quizzes_completed",
                    threshold=1,
                ),
            ]
        )
        db.commit()
    try:
        yield factory
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def client(db_factory: sessionmaker[Session]) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        with db_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def csrf(client: TestClient) -> str:
    response = client.get("/api/auth/csrf")
    assert response.status_code == 200
    return response.json()["csrf_token"]
