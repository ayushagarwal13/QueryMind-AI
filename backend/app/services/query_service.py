import logging

from time import perf_counter

from app.agents.workflow_manager import workflow_manager
from app.schemas.query_api import QueryResponse


logger = logging.getLogger(__name__)


# =========================================
# PROCESS NATURAL LANGUAGE QUESTION
# =========================================

def process_question(question: str) -> QueryResponse:

    start_time = perf_counter()

    try:

        # Retrieve the initialized agentic workflow.

        graph = workflow_manager.get_graph()

        # Execute the workflow.

        state = graph.invoke({

            "question": question

        })

        # =====================================
        # EXTRACT WORKFLOW STATUS
        # =====================================

        status = state.get("status", "failed")

        reason = state.get("reason")

        visited_nodes = state.get("trace", [])

        # =====================================
        # EXTRACT PLANNING METHOD
        # =====================================

        planning_method = None

        planning = state.get("planning")

        if planning is not None:

            plan = planning.plan

            if plan is not None:

                planning_method = plan.planning_method

        # =====================================
        # EXTRACT SQL VALIDATION STATISTICS
        # =====================================

        validation_status = None

        repair_attempts = None

        validation = state.get("validation")

        if validation is not None:

            validation_status = validation.status

            repair_attempts = validation.repair_attempts

        # =====================================
        # EXTRACT SUCCESSFUL QUERY RESULTS
        # =====================================

        sql = None

        result = None

        if status == "executed":

            generated_sql = state.get("generated_sql")

            execution = state.get("execution")

            if generated_sql is not None:

                sql = generated_sql.sql

            if execution is not None:

                result = execution

        # =====================================
        # PROTECT INTERNAL ERROR INFORMATION
        # =====================================

        if status == "failed":

            reason = "Unable to complete the request."

        # =====================================
        # CALCULATE TOTAL PIPELINE LATENCY
        # =====================================

        pipeline_latency_ms = (

            perf_counter() - start_time

        ) * 1000

        # =====================================
        # BUILD FINAL API RESPONSE
        # =====================================

        return QueryResponse(

            question=question,

            status=status,

            reason=reason,

            sql=sql,

            planning_method=planning_method,

            validation_status=validation_status,

            repair_attempts=repair_attempts,

            result=result,

            visited_nodes=visited_nodes,

            pipeline_latency_ms=round(
                pipeline_latency_ms,
                4
            )

        )

    except Exception as error:

        # Log the exception type without exposing
        # sensitive database or API information.

        logger.error(

            "Query processing failed: %s",

            type(error).__name__

        )

        pipeline_latency_ms = (

            perf_counter() - start_time

        ) * 1000

        return QueryResponse(

            question=question,

            status="failed",

            reason="Unable to complete the request.",

            pipeline_latency_ms=round(
                pipeline_latency_ms,
                4
            )

        )
