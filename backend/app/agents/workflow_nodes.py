import logging

from dataclasses import asdict
from time import perf_counter

from app.agents.workflow_state import WorkflowState

from app.agents.query_understanding_engine import (
    understand_query,
    WriteOperationError,
    InvalidQueryError
)

from app.agents.schema_linker import link_schema
from app.agents.llm_planner import plan_query_with_fallback
from app.agents.decision_engine import make_query_decision

from app.services.sql_builder import generate_sql
from app.security.sql_validator import validate_and_repair_sql
from app.services.sql_executor import execute_query

from app.llm.usage_tracker import capture_llm_usage


logger = logging.getLogger(__name__)


# =========================================
# GUARDED NODE WITH PERFORMANCE TRACKING
# =========================================

def guarded_node(name, function):

    def run(state: WorkflowState):

        trace = [
            *state.get("trace", []),
            name
        ]

        node_latency_ms = dict(
            state.get("node_latency_ms", {})
        )

        llm_usage_by_node = {
            node: dict(metrics)
            for node, metrics in state.get(
                "llm_usage_by_node", {}
            ).items()
        }

        start_time = perf_counter()

        # Each node receives an independent
        # LLM usage tracking context.

        with capture_llm_usage() as usage:

            try:

                updates = function(state)

            except Exception as error:

                logger.warning(
                    "Workflow node %s failed: %s",
                    name,
                    type(error).__name__
                )

                updates = {
                    "status": "failed",
                    "reason": f"Workflow failed at {name}."
                }

        elapsed_ms = (
            perf_counter() - start_time
        ) * 1000

        # Accumulate node execution latency.

        node_latency_ms[name] = (
            node_latency_ms.get(name, 0.0)
            + elapsed_ms
        )

        # Convert usage data into a serializable
        # dictionary.

        current_usage = asdict(usage)

        previous_usage = llm_usage_by_node.get(
            name,
            {}
        )

        # Preserve accumulated usage if the same
        # node is visited again.

        llm_usage_by_node[name] = {

            metric: previous_usage.get(metric, 0)
            + value

            for metric, value in current_usage.items()

        }

        return {

            **updates,

            "trace": trace,

            "node_latency_ms": node_latency_ms,

            "llm_usage_by_node": llm_usage_by_node

        }

    return run


# =========================================
# WORKFLOW NODE CREATION
# =========================================

def create_workflow_nodes(
    database_schema,
    retriever
):

    # =====================================
    # NODE 1 — QUERY UNDERSTANDING
    # =====================================

    def understanding_node(state):

        try:

            result = understand_query(
                state["question"]
            )

        except WriteOperationError:

            return {
                "status": "rejected",
                "reason": "Write operations are not allowed."
            }

        except InvalidQueryError:

            return {
                "status": "rejected",
                "reason": "Invalid user question."
            }

        if result.requires_clarification:

            return {
                "understanding": result,
                "status": "clarification_required",
                "reason": result.clarification_question
            }

        if result.operation != "read":

            return {
                "understanding": result,
                "status": "rejected",
                "reason": "Only read operations are supported."
            }

        return {
            "understanding": result,
            "status": "running"
        }

    # =====================================
    # NODE 2 — HYBRID RAG RETRIEVAL
    # =====================================

    def retrieval_node(state):

        result = retriever.retrieve(
            state["understanding"]
        )

        if result.status != "retrieved":

            return {
                "retrieval": result,
                "status": "review_required",
                "reason": (
                    "Database metadata retrieval unsuccessful."
                )
            }

        return {"retrieval": result}

    # =====================================
    # NODE 3 — SCHEMA LINKING
    # =====================================

    def schema_node(state):

        result = link_schema(
            state["retrieval"],
            database_schema
        )

        if not result.candidate_tables:

            return {
                "linked_schema": result,
                "status": "review_required",
                "reason": "No matching database tables found."
            }

        return {"linked_schema": result}

    # =====================================
    # NODE 4 — HYBRID QUERY PLANNING
    # =====================================

    def planning_node(state):

        result = plan_query_with_fallback(
            state["understanding"],
            state["linked_schema"],
            database_schema
        )

        if result.status != "planned":

            status = {
                "clarification_required": "clarification_required",
                "fallback_required": "review_required",
                "rejected": "rejected"
            }.get(result.status, "failed")

            return {
                "planning": result,
                "status": status,
                "reason": result.reason
            }

        if result.plan is None:

            return {
                "status": "failed",
                "reason": "Query plan is missing."
            }

        return {"planning": result}

    # =====================================
    # NODE 5 — SQL GENERATION
    # =====================================

    def generation_node(state):

        result = generate_sql(
            state["planning"].plan,
            database_schema
        )

        return {"generated_sql": result}

    # =====================================
    # NODE 6 — SQL VALIDATION AND REPAIR
    # =====================================

    def validation_node(state):

        result = validate_and_repair_sql(
            state["generated_sql"],
            state["planning"].plan,
            state["linked_schema"],
            database_schema
        )

        if (
            result.status not in {"validated", "repaired"}
            or result.generated_sql is None
        ):

            return {
                "validation": result,
                "status": "rejected",
                "reason": result.reason
            }

        return {
            "validation": result,
            "generated_sql": result.generated_sql
        }

    # =====================================
    # NODE 7 — DECISION ENGINE
    # =====================================

    def decision_node(state):

        result = make_query_decision(
            state["understanding"],
            state["planning"],
            state["validation"]
        )

        if result.action != "execute":

            return {
                "decision": result,
                "status": result.action,
                "reason": result.reason
            }

        return {"decision": result}

    # =====================================
    # NODE 8 — DATABASE EXECUTION
    # =====================================

    def execution_node(state):

        result = execute_query(
            state["understanding"],
            state["planning"],
            state["validation"],
            state["decision"],
            state["linked_schema"],
            database_schema
        )

        return {
            "execution": result,
            "status": result.status,
            "reason": result.reason
        }

    # =====================================
    # REGISTER WORKFLOW NODES
    # =====================================

    nodes = {
        "understanding": understanding_node,
        "retrieval": retrieval_node,
        "schema_linking": schema_node,
        "planning": planning_node,
        "generation": generation_node,
        "validation": validation_node,
        "decision": decision_node,
        "execution": execution_node
    }

    return {

        name: guarded_node(name, function)

        for name, function in nodes.items()

    }
