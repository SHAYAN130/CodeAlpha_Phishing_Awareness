from __future__ import annotations

import re
import json
from urllib import request as urllib_request
from urllib.error import HTTPError, URLError

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import require_csrf
from app.config import settings
from app.db import get_db
from app.models import AIAnalysisHistory, User
from app.dependencies import get_current_user
from app.schemas import (
    AssistantRequest,
    AssistantResponse,
    EmailAnalysisRequest,
    EmailAnalysisResponse,
)

router = APIRouter(prefix="/ai", tags=["AI and safety assistance"])

URL_PATTERN = re.compile(r"https?://[^\s]+|www\.[^\s]+", re.IGNORECASE)
DOMAIN_PATTERN = re.compile(r"(?:https?://)?(?:www\.)?([^/\s]+)", re.IGNORECASE)


def _ask_configured_provider(system_prompt: str, user_prompt: str) -> str | None:
    if settings.ai_provider not in {"openai", "openai-compatible"} or not settings.ai_api_key:
        return None
    endpoint = "https://api.openai.com/v1/chat/completions"
    payload = json.dumps({
        "model": settings.ai_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 500,
    }).encode("utf-8")
    http_request = urllib_request.Request(
        endpoint,
        data=payload,
        headers={
            "Authorization": f"Bearer {settings.ai_api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib_request.urlopen(http_request, timeout=12) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError):
        raise HTTPException(status_code=502, detail="The configured AI provider is unavailable. Try again shortly.")
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError):
        raise HTTPException(status_code=502, detail="The configured AI provider returned an invalid response.")


@router.post("/analyze-email", response_model=EmailAnalysisResponse, dependencies=[Depends(require_csrf)])
def analyze_email(
    payload: EmailAnalysisRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmailAnalysisResponse:
    text = f"{payload.sender}\n{payload.subject}\n{payload.body}".lower()
    score = 0
    warnings: list[str] = []

    urgency_terms = ("immediately", "urgent", "within 10 minutes", "final notice", "expires today", "act now")
    found_urgency = [term for term in urgency_terms if term in text]
    if found_urgency:
        score += 18
        warnings.append("Uses urgency or a deadline to pressure quick action.")

    credential_terms = ("password", "one-time code", "verification code", "bank account", "credit card", "gift card")
    found_credentials = [term for term in credential_terms if term in text]
    if found_credentials:
        score += 24
        warnings.append("Requests passwords, codes, payment data, or gift cards.")

    action_terms = ("verify", "confirm account", "reset password", "sign in", "pay now", "open attachment")
    found_actions = [term for term in action_terms if term in text]
    if found_actions:
        score += 12
        warnings.append("Uses a request to verify, sign in, pay, or open something.")

    urls = URL_PATTERN.findall(text)
    if urls:
        score += 12
        warnings.append("Contains links or web addresses that should be checked through a trusted route.")
    domains = {
        match.group(1).lower()
        for match in DOMAIN_PATTERN.finditer(text)
        if "." in match.group(1)
    }
    suspicious_tlds = ("zip", "click", "top", "link", "work", "live")
    if any(domain.rsplit(".", 1)[-1] in suspicious_tlds for domain in domains):
        score += 10
        warnings.append("Contains a domain associated with a higher-risk or uncommon top-level domain.")
    if re.search(r"https?://(?:\d{1,3}\.){3}\d{1,3}", text):
        score += 14
        warnings.append("Uses an IP address instead of a recognizable domain name.")

    attachment_terms = ("attachment", "invoice", "document", ".exe", ".zip", ".html")
    found_attachment = [term for term in attachment_terms if term in text]
    if found_attachment:
        score += 12
        warnings.append("Mentions an attachment or potentially risky file type.")

    mismatches = ("reply to this email", "from an unfamiliar address", "suspicious domain")
    if any(term in text for term in mismatches):
        score += 10
        warnings.append("Uses an unusual or unverifiable response route.")

    score = min(score, 100)
    if score >= 65:
        classification = "phishing"
    elif score >= 30:
        classification = "suspicious"
    else:
        classification = "legitimate"

    actions = [
        "Do not open attachments or links from the sample.",
        "Verify the sender and request using a known phone number, bookmark, or application.",
        "Never provide passwords, verification codes, payment details, or gift-card codes.",
    ]
    if classification != "legitimate":
        actions.append("Report the message through your organization's phishing-reporting process.")

    explanation = (
        "This result comes from a transparent local rule engine, not an AI model. "
        f"It found {len(warnings)} warning category/categories and assigned a score of {score}/100."
    )
    source = "local-rule-engine"
    provider_answer = _ask_configured_provider(
        "You are a cybersecurity email safety analyst. Return only JSON with risk_score (0-100), "
        "classification (legitimate, suspicious, or phishing), warning_signs (array), explanation, "
        "and recommended_actions (array). Never claim to inspect attachments or accounts directly.",
        f"Sender: {payload.sender}\nSubject: {payload.subject}\nBody: {payload.body}",
    )
    if provider_answer:
        try:
            provider_data = json.loads(provider_answer)
            provider_score = int(provider_data["risk_score"])
            provider_classification = str(provider_data["classification"]).lower()
            if 0 <= provider_score <= 100 and provider_classification in {"legitimate", "suspicious", "phishing"}:
                score = provider_score
                classification = provider_classification
                warnings = [str(item) for item in provider_data.get("warning_signs", [])][:20]
                actions = [str(item) for item in provider_data.get("recommended_actions", [])][:20]
                explanation = str(provider_data["explanation"])
                source = "configured-ai-provider"
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            raise HTTPException(status_code=502, detail="The configured AI provider returned invalid email analysis JSON.")

    result = EmailAnalysisResponse(
        risk_score=score,
        classification=classification,
        warning_signs=warnings or ["No strong rule-based warning signs were detected."],
        explanation=explanation,
        recommended_actions=actions,
        analysis_source=source,
    )
    db.add(AIAnalysisHistory(
        user_id=user.id,
        sender=payload.sender,
        subject=payload.subject,
        risk_score=result.risk_score,
        classification=result.classification,
        warning_signs=result.warning_signs,
        analysis_source=result.analysis_source,
    ))
    db.commit()
    return result


@router.post("/assistant", response_model=AssistantResponse, dependencies=[Depends(require_csrf)])
def assistant(payload: AssistantRequest) -> AssistantResponse:
    question = payload.question.lower()
    topics: list[str] = []
    answers: list[str] = []

    if any(word in question for word in ("password", "credential", "account")):
        topics.append("password and account security")
        answers.append(
            "Use a unique password for every important account, enable multi-factor authentication, "
            "and change exposed passwords promptly through a trusted service."
        )
    if any(word in question for word in ("phish", "email", "sms", "smish", "message")):
        topics.append("phishing awareness")
        answers.append(
            "Pause on unexpected requests. Check the sender and domain, do not open unfamiliar attachments, "
            "and verify through a separate known channel."
        )
    if any(word in question for word in ("malware", "virus", "download", "attachment")):
        topics.append("malware awareness")
        answers.append(
            "Do not execute unexpected attachments or installers. Disconnect the device if it behaves unexpectedly "
            "and use your organization's incident process."
        )
    if any(word in question for word in ("social engineering", "urgent", "payment", "gift card")):
        topics.append("social engineering")
        answers.append(
            "Urgency, authority, secrecy, and fear are common manipulation signals. Verify unusual requests independently."
        )
    if any(word in question for word in ("report", "incident", "clicked", "opened")):
        topics.append("incident reporting")
        answers.append(
            "Stop interacting, preserve relevant messages or screenshots, and report promptly to IT or security "
            "using an official contact method."
        )

    if not answers:
        topics = ["general cybersecurity"]
        answers = [
            "Keep systems updated, use unique passwords and multi-factor authentication, "
            "back up important data, verify unexpected requests, and report suspicious activity promptly."
        ]

    answer = " ".join(answers)
    source = "local-safe-fallback"
    provider_answer = _ask_configured_provider(
        "You are a safe cybersecurity awareness assistant. Give practical defensive guidance only. "
        "Do not provide harmful instructions or request passwords or credentials.",
        payload.question,
    )
    if provider_answer:
        answer = provider_answer
        source = "configured-ai-provider"
    return AssistantResponse(
        answer=answer,
        topics=topics,
        response_source=source,
    )


@router.get("/history")
def analysis_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    rows = db.scalars(
        select(AIAnalysisHistory)
        .where(AIAnalysisHistory.user_id == user.id)
        .order_by(AIAnalysisHistory.created_at.desc())
        .limit(50)
    ).all()
    return [
        {
            "id": row.id,
            "sender": row.sender,
            "subject": row.subject,
            "risk_score": row.risk_score,
            "classification": row.classification,
            "analysis_source": row.analysis_source,
            "created_at": row.created_at,
        }
        for row in rows
    ]
