from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.pool import StaticPool


def test_initial_migration_creates_schema_and_only_curriculum_data() -> None:
    engine = create_engine("sqlite://", poolclass=StaticPool)
    config = Config(str(Path(__file__).parents[1] / "alembic.ini"))
    config.attributes["connection"] = engine.connect()

    try:
        command.upgrade(config, "head")
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert {
            "users",
            "roles",
            "user_profiles",
            "lessons",
            "lesson_categories",
            "lesson_progress",
            "quiz_questions",
            "quiz_options",
            "quiz_attempts",
            "quiz_answers",
            "achievements",
            "user_achievements",
            "certificates",
            "activity_logs",
            "training_scenarios",
        } <= tables
        with engine.connect() as connection:
            assert connection.scalar(text("select count(*) from users")) == 0
            assert connection.scalar(text("select count(*) from quiz_attempts")) == 0
            assert connection.scalar(text("select count(*) from lessons")) == 6
            assert connection.scalar(text("select count(*) from training_scenarios")) == 8
    finally:
        config.attributes["connection"].close()
        engine.dispose()
