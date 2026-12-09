from typing import Literal
from typing_extensions import TypedDict

from app.schemas.query_understanding import QueryUnderstanding
from app.schemas.query_plan import PlanningResult
from app.schemas.query_decision import QueryDecision
from app.schemas.query_execution import QueryExecutionResult

from app.rag.hybrid_retriever import HybridRetrievalResult
from app.agents.schema_linker import SchemaLinkResult

from app.services.sql_builder import GeneratedSQL
from app.security.sql_validator import SQLValidationResult


class WorkflowInput(TypedDict):

    question: str


class WorkflowState(TypedDict, total=False):

    question: str

    understanding: QueryUnderstanding

    retrieval: HybridRetrievalResult

    linked_schema: SchemaLinkResult

    planning: PlanningResult

    generated_sql: GeneratedSQL

    validation: SQLValidationResult

    decision: QueryDecision

    execution: QueryExecutionResult

    status: Literal[
        "running",
        "executed",
        "clarification_required",
        "review_required",
        "rejected",
        "failed"
    ]

    reason: str | None

    trace: list[str]

    # Node-level performance instrumentation

    node_latency_ms: dict[str, float]

    # Node-level LLM usage instrumentation

    llm_usage_by_node: dict[str, dict[str, int | float]]
