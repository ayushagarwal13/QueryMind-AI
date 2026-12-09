from typing import Literal

from pydantic import BaseModel, Field


class QueryDecision(BaseModel):

    action: Literal[
        "execute",
        "clarification_required",
        "review_required",
        "rejected"
    ]

    reason: str

    evidence: list[str] = Field(
        default_factory=list
    )
