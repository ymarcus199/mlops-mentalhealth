"""Screening router: PHQ-9 and GAD-7 assessments."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_current_user, get_db
from app.models.screening import ScreeningResult
from app.models.user import User
from app.schemas.screening import (
    ScreeningQuestion,
    ScreeningQuestionnaire,
    ScreeningResultRead,
    ScreeningSubmit,
)
from app.services.crisis import get_crisis_response
from app.services.screening import load_questionnaire, score_screening

router = APIRouter(prefix="/screening", tags=["screening"])


@router.get("/{screening_type}", response_model=ScreeningQuestionnaire)
async def get_screening_questionnaire(
    screening_type: str,
    lang: str = Query("en", pattern=r"^(en|hi|kn)$"),
) -> ScreeningQuestionnaire:
    """Retrieve questionnaire questions and options for PHQ-9 or GAD-7."""
    stype = screening_type.lower()
    if stype not in ("phq9", "gad7"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown assessment type '{screening_type}'. Expected 'phq9' or 'gad7'.",
        )

    data = load_questionnaire(stype, lang)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Questionnaire for '{screening_type}' in language '{lang}' not found.",
        )

    questions = [
        ScreeningQuestion(
            index=q["index"],
            text=q["text"],
            options=q["options"],
        )
        for q in data["questions"]
    ]

    return ScreeningQuestionnaire(
        type=data["type"],
        title=data["title"],
        description=data["description"],
        questions=questions,
        needs_native_review=data.get("needs_native_review", False),
    )


@router.post(
    "/{screening_type}", response_model=ScreeningResultRead, status_code=status.HTTP_201_CREATED
)
async def submit_screening(
    screening_type: str,
    payload: ScreeningSubmit,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ScreeningResultRead:
    """Submit screening answers, compute score, determine severity, and save result."""
    stype = screening_type.lower()
    if stype not in ("phq9", "gad7"):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown assessment type '{screening_type}'. Expected 'phq9' or 'gad7'.",
        )

    try:
        evaluation = score_screening(stype, payload.answers)
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    result_id = str(uuid.uuid4())
    now = datetime.now(UTC)

    result_entry = ScreeningResult(
        id=result_id,
        user_id=current_user.id,
        type=stype,
        answers=json.dumps(payload.answers),
        total=evaluation["total"],
        severity_label=evaluation["severity_label"],
        item9_flag=evaluation["item9_flag"],
        created_at=now,
    )
    db.add(result_entry)
    await db.flush()

    sos_payload = None
    if evaluation.get("item9_flag"):
        crisis_data = get_crisis_response(language=current_user.language)
        sos_payload = crisis_data.get("sos")

    return ScreeningResultRead(
        id=result_id,
        type=stype,
        answers=payload.answers,
        total=evaluation["total"],
        severity_label=evaluation["severity_label"],
        item9_flag=evaluation["item9_flag"],
        interpretation=evaluation["interpretation"],
        next_steps=evaluation["next_steps"],
        sos=sos_payload,
        created_at=now,
    )
