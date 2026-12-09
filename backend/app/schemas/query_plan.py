from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


ScalarValue = str | int | float


class PlanModel(BaseModel):

    model_config = ConfigDict(extra="forbid")


class SelectItem(PlanModel):

    column: str

    aggregation: Literal[
        "sum", "count", "avg", "min", "max"
    ] | None = None

    alias: str = Field(
        pattern=r"^[a-zA-Z_][a-zA-Z0-9_]*$"
    )


class FilterCondition(PlanModel):

    column: str

    operator: Literal[
        "eq", "neq", "gt", "gte", "lt", "lte", "in"
    ]

    values: list[ScalarValue] = Field(
        min_length=1
    )


class SortItem(PlanModel):

    alias: str

    direction: Literal["asc", "desc"] = "asc"


class JoinRelationship(PlanModel):

    source_table: str
    source_columns: list[str]

    target_table: str
    target_columns: list[str]


class PlanDraft(PlanModel):

    base_table: str

    selections: list[SelectItem] = Field(
        min_length=1
    )

    filters: list[FilterCondition] = Field(
        default_factory=list
    )

    group_by: list[str] = Field(
        default_factory=list
    )

    order_by: list[SortItem] = Field(
        default_factory=list
    )

    limit: int | None = Field(
        default=None,
        gt=0,
        le=1000
    )


class QueryPlan(PlanDraft):

    required_tables: list[str]

    joins: list[JoinRelationship] = Field(
        default_factory=list
    )

    planning_method: Literal["python", "llm"]


class PlanningResult(PlanModel):

    status: Literal[
        "planned",
        "fallback_required",
        "clarification_required",
        "rejected"
    ]

    plan: QueryPlan | None = None

    reason: str | None = None


class LLMPlanningResponse(PlanModel):

    status: Literal[
        "planned",
        "clarification_required",
        "unsupported"
    ]

    draft: PlanDraft | None = None

    reason: str | None = None
