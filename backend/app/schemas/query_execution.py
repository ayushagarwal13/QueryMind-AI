from typing import Any, Literal

from pydantic import BaseModel, Field


class QueryExecutionResult(BaseModel):

    status: Literal[
        "executed",
        "rejected",
        "failed"
    ]

    columns: list[str] = Field(default_factory=list)

    rows: list[dict[str, Any]] = Field(
        default_factory=list
    )

    row_count: int = 0

    execution_time_ms: float = 0.0

    explain_time_ms: float = 0.0

    database_validation_passed: bool = False

    reason: str | None = None
