from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from fastapi.testclient import TestClient

from app.models import Role, User


def register(client: TestClient, csrf: str, email: str = "learner@example.com") -> dict[str, object]:
    response = client.post(
        "/api/auth/register",
        headers={"X-CSRF-Token": csrf},
        json={"username": "learner.one", "email": email, "password": "a-very-safe-passphrase"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_registration_login_and_me_are_secure(client: TestClient, csrf: str, db_factory: sessionmaker[Session]) -> None:
    user = register(client, csrf)
    assert user["email"] == "learner@example.com"
    assert "password_hash" not in user
    assert "phishaware_session" in client.cookies
    with db_factory() as db:
        record = db.scalar(select(User).where(User.email == "learner@example.com"))
        assert record is not None
        assert record.password_hash != "a-very-safe-passphrase"
        assert record.password_hash.startswith("$argon2id$")

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["id"] == user["id"]

    client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})
    client.cookies.delete("phishaware_session")
    logged_in = client.post(
        "/api/auth/login",
        headers={"X-CSRF-Token": csrf},
        json={"email": "learner@example.com", "password": "a-very-safe-passphrase"},
    )
    assert logged_in.status_code == 200
    assert "password_hash" not in logged_in.json()


def test_registration_requires_csrf_and_rejects_duplicate(client: TestClient, csrf: str) -> None:
    response = client.post(
        "/api/auth/register",
        json={"username": "learner.one", "email": "learner@example.com", "password": "a-very-safe-passphrase"},
    )
    assert response.status_code == 403
    register(client, csrf)
    duplicate = client.post(
        "/api/auth/register",
        headers={"X-CSRF-Token": csrf},
        json={"username": "other.name", "email": "learner@example.com", "password": "another-safe-passphrase"},
    )
    assert duplicate.status_code == 409


def test_protected_user_and_admin_routes_enforce_authorization(client: TestClient, csrf: str) -> None:
    assert client.get("/api/users/me").status_code == 401
    register(client, csrf)
    assert client.get("/api/users/me").status_code == 200
    assert client.get("/api/admin/dashboard").status_code == 403


def test_lessons_completion_progress_and_achievement(client: TestClient, csrf: str) -> None:
    register(client, csrf)
    lessons = client.get("/api/lessons")
    assert lessons.status_code == 200
    assert len(lessons.json()) == 1
    assert client.get("/api/categories").status_code == 200

    lesson_id = lessons.json()[0]["id"]
    complete = client.post(f"/api/lessons/{lesson_id}/complete", headers={"X-CSRF-Token": csrf})
    assert complete.status_code == 201
    assert client.post(f"/api/lessons/{lesson_id}/complete", headers={"X-CSRF-Token": csrf}).status_code == 201
    progress = client.get("/api/progress/lessons")
    assert progress.json()["completed_count"] == 1
    assert client.get("/api/achievements/my").json()[0]["earned"] is True


def test_quiz_score_is_calculated_by_server_and_certificate_verifies(client: TestClient, csrf: str) -> None:
    register(client, csrf)
    questions = client.get("/api/quizzes/1/questions")
    assert questions.status_code == 200
    assert len(questions.json()) == 1
    question = questions.json()[0]
    correct_option_id = next(option["id"] for option in question["options"] if option["text"] == "Verify independently")
    submitted = client.post(
        "/api/quizzes/1/submit",
        headers={"X-CSRF-Token": csrf},
        json={
            "score": 999,
            "answers": [{"question_id": question["id"], "option_id": correct_option_id}],
        },
    )
    assert submitted.status_code == 201, submitted.text
    assert submitted.json()["score"] == 1
    assert submitted.json()["passed"] is True

    lesson_id = client.get("/api/lessons").json()[0]["id"]
    assert client.post(f"/api/lessons/{lesson_id}/complete", headers={"X-CSRF-Token": csrf}).status_code == 201
    certificate = client.post("/api/certificates/issue", headers={"X-CSRF-Token": csrf})
    assert certificate.status_code == 201, certificate.text
    verification_id = certificate.json()["verification_id"]
    verified = client.get(f"/api/certificates/verify/{verification_id}")
    assert verified.status_code == 200
    assert verified.json()["valid"] is True


def test_training_feedback_never_exposes_correct_answer_in_scenario(client: TestClient, csrf: str) -> None:
    register(client, csrf)
    scenarios = client.get("/api/training/scenarios")
    assert scenarios.status_code == 200
    scenario = scenarios.json()[0]
    assert "correct_index" not in scenario
    result = client.post(
        f"/api/training/scenarios/{scenario['id']}/submit",
        headers={"X-CSRF-Token": csrf},
        json={"option_id": 1},
    )
    assert result.status_code == 201
    assert result.json()["correct"] is True
    assert result.json()["explanation"]


def test_swagger_and_openapi_are_available_and_include_registered_routes(client: TestClient) -> None:
    docs = client.get("/api/docs")
    openapi = client.get("/api/openapi.json")
    assert docs.status_code == 200
    assert openapi.status_code == 200
    paths = openapi.json()["paths"]
    assert "/api/auth/register" in paths
    assert "/api/admin/users/{user_id}" in paths
    assert "/api/quizzes/{quiz_id}/submit" in paths


def test_ai_fallback_and_leaderboard_do_not_expose_email(client: TestClient, csrf: str) -> None:
    register(client, csrf)
    analyzed = client.post(
        "/api/ai/analyze-email",
        headers={"X-CSRF-Token": csrf},
        json={
            "sender": "alerts@unknown.test",
            "subject": "Immediate password verification",
            "body": "Act now. Verify your password and enter a one-time code.",
        },
    )
    assert analyzed.status_code == 200
    assert analyzed.json()["analysis_source"] == "local-rule-engine"
    assert analyzed.json()["risk_score"] >= 30

    assistant = client.post(
        "/api/ai/assistant",
        headers={"X-CSRF-Token": csrf},
        json={"question": "How should I report a suspicious email?"},
    )
    assert assistant.status_code == 200
    assert assistant.json()["response_source"] == "local-safe-fallback"

    leaderboard = client.get("/api/leaderboard")
    assert leaderboard.status_code == 200
    assert all("email" not in item for item in leaderboard.json())
