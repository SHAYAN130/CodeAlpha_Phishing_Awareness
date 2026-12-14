from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.dependencies import get_current_user, require_csrf
from app.models import ActivityLog, TrainingAttempt, TrainingScenario, User
from app.schemas import ScenarioFeedback, ScenarioRead, ScenarioSubmit

router = APIRouter(prefix="/training", tags=["phishing training"])
SUPPORTED_SCENARIO_TYPES = {
    "email-phishing",
    "sms-phishing",
    "voice-phishing",
    "qr-phishing",
    "spear-phishing",
    "whaling",
    "clone-phishing",
    "fake-websites",
}


def _scenario_read(scenario: TrainingScenario) -> ScenarioRead:
    return ScenarioRead(
        id=scenario.id,
        slug=scenario.slug,
        title=scenario.title,
        category=scenario.category,
        scenario_text=scenario.scenario_text,
        options=[{"id": index, "text": item["text"]} for index, item in enumerate(scenario.options)],
    )


@router.get("/scenarios", response_model=list[ScenarioRead])
def list_scenarios(
    category: str | None = None,
    db: Session = Depends(get_db),
) -> list[ScenarioRead]:
    statement = select(TrainingScenario).where(TrainingScenario.is_published.is_(True))
    if category:
        statement = statement.where(TrainingScenario.category == category)
    return [_scenario_read(item) for item in db.scalars(statement.order_by(TrainingScenario.id)).all()]


@router.get("/scenarios/{scenario_id}", response_model=ScenarioRead)
def get_scenario(scenario_id: int, db: Session = Depends(get_db)) -> ScenarioRead:
    scenario = db.scalar(
        select(TrainingScenario).where(
            TrainingScenario.id == scenario_id,
            TrainingScenario.is_published.is_(True),
        )
    )
    if scenario is None:
        raise HTTPException(status_code=404, detail="Training scenario not found.")
    return _scenario_read(scenario)


@router.post(
    "/scenarios/{scenario_id}/submit",
    response_model=ScenarioFeedback,
    status_code=201,
    dependencies=[Depends(require_csrf)],
)
def submit_scenario(
    scenario_id: int,
    payload: ScenarioSubmit,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScenarioFeedback:
    scenario = db.scalar(
        select(TrainingScenario).where(TrainingScenario.id == scenario_id, TrainingScenario.is_published.is_(True))
    )
    if scenario is None:
        raise HTTPException(status_code=404, detail="Training scenario not found.")
    if not 0 <= payload.option_id < len(scenario.options):
        raise HTTPException(status_code=422, detail="Select a valid scenario answer.")
    correct = payload.option_id == scenario.correct_index
    attempt = TrainingAttempt(
        user_id=user.id,
        scenario_id=scenario.id,
        selected_index=payload.option_id,
        is_correct=correct,
    )
    db.add(attempt)
    db.add(ActivityLog(user_id=user.id, event_type="training.scenario_completed", details={"scenario_id": scenario.id}))
    db.commit()
    db.refresh(attempt)
    return ScenarioFeedback(attempt_id=attempt.id, correct=correct, explanation=scenario.explanation)


@router.get("/history")
def training_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict[str, object]]:
    rows = db.execute(
        select(TrainingAttempt, TrainingScenario)
        .join(TrainingScenario, TrainingScenario.id == TrainingAttempt.scenario_id)
        .where(TrainingAttempt.user_id == user.id)
        .order_by(TrainingAttempt.completed_at.desc())
        .limit(100)
    ).all()
    return [
        {
            "attempt_id": attempt.id,
            "scenario_id": scenario.id,
            "title": scenario.title,
            "category": scenario.category,
            "correct": attempt.is_correct,
            "completed_at": attempt.completed_at,
        }
        for attempt, scenario in rows
    ]
