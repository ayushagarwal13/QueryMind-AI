from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.query_execution import QueryExecutionResult


# =========================================
# QUERY REQUEST SCHEMA
# =========================================

class QueryRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    question: str = Field(
        min_length=1,
        max_length=1000
    )


# =========================================
# QUERY RESPONSE SCHEMA
# =========================================

class QueryResponse(BaseModel):

    question: str

    status: Literal[
        "executed",
        "clarification_required",
        "review_required",
        "rejected",
        "failed"
    ]

    reason: str | None = None

    sql: str | None = None

    planning_method: str | None = None

    # SQL validation information

    validation_status: Literal[
        "validated",
        "repaired",
        "rejected"
    ] | None = None

    repair_attempts: int | None = Field(
        default=None,
        ge=0
    )

    # Database execution results

    result: QueryExecutionResult | None = None

    # Workflow information

    visited_nodes: list[str] = Field(
        default_factory=list
    )

    pipeline_latency_ms: float = 0.0
