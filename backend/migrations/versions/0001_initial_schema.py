"""Create the initial PhishAware schema without dropping existing tables."""

from alembic import op
import sqlalchemy as sa

from app.db import Base
from app import models  # noqa: F401
from app.seed_content import ACHIEVEMENTS, LESSONS, QUIZ_QUESTIONS, TRAINING_SCENARIOS

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind, checkfirst=True)
    tables = Base.metadata.tables
    for role_id, name in (("learner", "Learner"), ("admin", "Administrator")):
        exists = bind.execute(sa.select(tables["roles"].c.id).where(tables["roles"].c.id == role_id)).first()
        if exists is None:
            bind.execute(tables["roles"].insert().values(id=role_id, name=name))

    category_names = {
        "fundamentals": "Fundamentals",
        "email-safety": "Email safety",
        "mobile-safety": "Mobile safety",
        "web-safety": "Web safety",
        "people-and-process": "People and process",
        "account-security": "Account security",
    }
    categories = tables["lesson_categories"]
    for slug, name in category_names.items():
        exists = bind.execute(sa.select(categories.c.id).where(categories.c.slug == slug)).first()
        if exists is None:
            bind.execute(categories.insert().values(slug=slug, name=name))
    category_ids = dict(bind.execute(sa.select(categories.c.slug, categories.c.id)).all())

    lessons = tables["lessons"]
    for lesson in LESSONS:
        exists = bind.execute(sa.select(lessons.c.id).where(lessons.c.slug == lesson["slug"])).first()
        if exists is None:
            bind.execute(
                lessons.insert().values(
                    category_id=category_ids[lesson["category"]],
                    slug=lesson["slug"],
                    title=lesson["title"],
                    summary=lesson["summary"],
                    content=lesson["content"],
                    difficulty=lesson["difficulty"],
                    estimated_minutes=lesson["estimated_minutes"],
                    is_published=True,
                )
            )

    quizzes = tables["quizzes"]
    quiz_slug = "phishing-awareness-check"
    quiz_row = bind.execute(sa.select(quizzes.c.id).where(quizzes.c.slug == quiz_slug)).first()
    if quiz_row is None:
        quiz_id = bind.execute(
            quizzes.insert()
            .values(
                slug=quiz_slug,
                title="Phishing awareness knowledge check",
                description="Practice recognizing common social-engineering warning signs.",
                difficulty="beginner",
                pass_percent=70,
                is_published=True,
            )
            .returning(quizzes.c.id)
        ).scalar_one()
    else:
        quiz_id = quiz_row.id
    questions = tables["quiz_questions"]
    options = tables["quiz_options"]
    for position, item in enumerate(QUIZ_QUESTIONS):
        question_row = bind.execute(
            sa.select(questions.c.id).where(
                questions.c.quiz_id == quiz_id,
                questions.c.prompt == item["prompt"],
            )
        ).first()
        if question_row is not None:
            continue
        question_id = bind.execute(
            questions.insert()
            .values(
                quiz_id=quiz_id,
                prompt=item["prompt"],
                explanation=item["explanation"],
                position=position,
            )
            .returning(questions.c.id)
        ).scalar_one()
        for option_position, text in enumerate(item["options"]):
            bind.execute(
                options.insert().values(
                    question_id=question_id,
                    text=text,
                    position=option_position,
                    is_correct=option_position == item["answer"],
                )
            )

    scenarios = tables["training_scenarios"]
    for item in TRAINING_SCENARIOS:
        exists = bind.execute(sa.select(scenarios.c.id).where(scenarios.c.slug == item["slug"])).first()
        if exists is None:
            bind.execute(
                scenarios.insert().values(
                    slug=item["slug"],
                    title=item["title"],
                    category=item["category"],
                    scenario_text=item["scenario_text"],
                    options=item["options"],
                    correct_index=item["answer"],
                    explanation=item["explanation"],
                    is_published=True,
                )
            )

    achievements = tables["achievements"]
    for item in ACHIEVEMENTS:
        exists = bind.execute(sa.select(achievements.c.id).where(achievements.c.slug == item["slug"])).first()
        if exists is None:
            bind.execute(achievements.insert().values(**item))


def downgrade() -> None:
    # Schema/data removal is intentionally not automated; preserve user records.
    pass
