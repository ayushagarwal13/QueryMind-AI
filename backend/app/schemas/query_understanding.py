from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator
)


class QueryUnderstanding(BaseModel):

    model_config = ConfigDict(extra="forbid")

    original_query: str = Field(min_length=1)

    intent: str = "unknown"

    entities: list[str] = Field(default_factory=list)

    keywords: list[str] = Field(default_factory=list)

    metrics: list[str] = Field(default_factory=list)

    filters: dict[str, str | list[str]] = Field(
        default_factory=dict
    )

    aggregation: Literal[
        "sum", "count", "avg", "min", "max"
    ] | None = None

    group_by: list[str] = Field(default_factory=list)

    sort_order: Literal["asc", "desc"] | None = None

    limit: int | None = Field(default=None, gt=0)

    operation: Literal[
        "read", "write", "unknown"
    ] = "unknown"

    requires_clarification: bool = False

    clarification_question: str | None = None

    extraction_method: Literal[
        "python", "llm", "hybrid", "unknown"
    ] = "unknown"

    @field_validator("filters", mode="before")
    @classmethod
    def normalize_filter_values(cls, filters):

        if not isinstance(filters, dict):

            return filters

        def normalize(value):

            if type(value) in (int, float):

                return str(value)

            return value

        normalized_filters = {}

        for key, value in filters.items():

            if isinstance(value, list):

                normalized_filters[key] = [
                    normalize(item)
                    for item in value
                ]

            else:

                normalized_filters[key] = normalize(
                    value
                )

        return normalized_filters
