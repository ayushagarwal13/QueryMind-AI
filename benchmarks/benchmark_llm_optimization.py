import argparse
import json
import platform

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import numpy as np

from sqlalchemy import text

from app.config import settings

from app.agents.workflow_manager import workflow_manager

from app.db.readonly_connection import get_reader_engine


REPETITIONS = 5


# =========================================
# BENCHMARK QUERIES AND REFERENCE SQL
# =========================================

TEST_CASES = {

    "revenue_ranking": {

        "question": "Rank cities by revenue in 2024",

        "reference_sql": """
            SELECT
                c.city,
                SUM(p.amount) AS total_revenue
            FROM public.payments p
            JOIN public.orders o
                ON p.order_id = o.order_id
            JOIN public.customers c
                ON o.customer_id = c.customer_id
            WHERE p.payment_status = 'successful'
                AND o.order_date >= '2024-01-01'
                AND o.order_date < '2025-01-01'
            GROUP BY c.city
            ORDER BY total_revenue DESC
        """,

        "label_column": "city",

        "value_column": "total_revenue",

        "ordered": True

    },

    "product_filtering": {

        "question": "Show products with price above 500",

        "reference_sql": """
            SELECT
                product_name,
                unit_price
            FROM public.products
            WHERE unit_price > 500
        """,

        "label_column": "product_name",

        "value_column": "unit_price",

        "ordered": False

    }

}


# =========================================
# INDEPENDENT REFERENCE RESULTS
# =========================================

def get_reference_results(test_case):

    engine = get_reader_engine()

    with engine.begin() as connection:

        connection.execute(
            text("SET TRANSACTION READ ONLY")
        )

        connection.execute(
            text("SET LOCAL statement_timeout = '5s'")
        )

        rows = connection.execute(

            text(test_case["reference_sql"])

        ).mappings().all()

    return [dict(row) for row in rows]


# =========================================
# NORMALIZE DATABASE RESULTS
# =========================================

def normalize_rows(rows, test_case):

    normalized = [

        (
            row[test_case["label_column"]],

            Decimal(
                str(row[test_case["value_column"]])
            )
        )

        for row in rows

    ]

    if not test_case["ordered"]:

        normalized.sort()

    return normalized


# =========================================
# AGGREGATE NODE-LEVEL LLM USAGE
# =========================================

def aggregate_llm_usage(state):

    totals = {

        "attempted_calls": 0,

        "successful_calls": 0,

        "failed_calls": 0,

        "responses_with_token_usage": 0,

        "responses_without_token_usage": 0,

        "prompt_tokens": 0,

        "completion_tokens": 0,

        "total_tokens": 0,

        "request_latency_ms": 0.0

    }

    node_usage = state.get(
        "llm_usage_by_node",
        {}
    )

    for metrics in node_usage.values():

        for key in totals:

            totals[key] += metrics[key]

    tracking_valid = (

        bool(node_usage)

        and set(node_usage) == set(
            state.get("trace", [])
        )

        and totals["attempted_calls"] == (
            totals["successful_calls"]
            + totals["failed_calls"]
        )

        and totals["successful_calls"] == (
            totals["responses_with_token_usage"]
            + totals["responses_without_token_usage"]
        )

    )

    complete_token_accounting = (

        tracking_valid

        and totals["failed_calls"] == 0

        and totals["responses_without_token_usage"] == 0

    )

    return (
        totals,
        tracking_valid,
        complete_token_accounting
    )


# =========================================
# EXECUTE ONE BENCHMARK QUERY
# =========================================

def benchmark_query(
    graph,
    test_case,
    reference_rows
):

    start = perf_counter()

    state = graph.invoke({

        "question": test_case["question"]

    })

    graph_latency_ms = (
        perf_counter() - start
    ) * 1000

    usage, tracking_valid, complete_usage = (
        aggregate_llm_usage(state)
    )

    execution = state.get("execution")

    if execution is not None:

        if hasattr(execution, "model_dump"):

            execution = execution.model_dump()

    else:

        execution = {}

    actual_rows = execution.get(
        "rows",
        []
    )

    result_correct = False

    if state.get("status") == "executed":

        try:

            result_correct = (

                normalize_rows(
                    actual_rows,
                    test_case
                )

                == normalize_rows(
                    reference_rows,
                    test_case
                )

                and execution.get("row_count")
                == len(reference_rows)

                and execution.get(
                    "database_validation_passed"
                ) is True

            )

        except (KeyError, TypeError, ValueError, ArithmeticError):

            result_correct = False

    understanding = state.get(
        "understanding"
    )

    planning = state.get("planning")

    validation = state.get("validation")

    validation_passed = (

        validation is not None

        and validation.status in {
            "validated",
            "repaired"
        }

    )

    return {

        "status": state.get("status"),

        "graph_latency_ms": graph_latency_ms,

        "understanding_method": (
            understanding.extraction_method
            if understanding is not None
            else None
        ),

        "planning_method": (
            planning.plan.planning_method
            if planning is not None
            and planning.plan is not None
            else None
        ),

        "validation_passed": validation_passed,

        "expected_rows": len(reference_rows),

        "actual_rows": len(actual_rows),

        "result_correct": result_correct,

        "tracking_valid": tracking_valid,

        "complete_token_accounting": complete_usage,

        "node_latency_ms": state.get(
            "node_latency_ms",
            {}
        ),

        "llm_usage": usage,

        "llm_usage_by_node": state.get(
            "llm_usage_by_node",
            {}
        )

    }


# =========================================
# CALCULATE BENCHMARK STATISTICS
# =========================================

def summarize_runs(runs):

    latencies = [

        run["graph_latency_ms"]

        for run in runs

    ]

    total_calls = sum(

        run["llm_usage"]["attempted_calls"]

        for run in runs

    )

    total_tokens = sum(

        run["llm_usage"]["total_tokens"]

        for run in runs

    )

    correct_runs = sum(

        run["result_correct"]

        for run in runs

    )

    llm_free_runs = sum(

        run["tracking_valid"]

        and run["llm_usage"]["attempted_calls"] == 0

        for run in runs

    )

    complete_usage = all(

        run["complete_token_accounting"]

        for run in runs

    )

    passed = all(

        run["result_correct"]

        and run["validation_passed"]

        and run["tracking_valid"]

        and run["llm_usage"]["failed_calls"] == 0

        for run in runs

    )

    return {

        "repetitions": len(runs),

        "correct_runs": correct_runs,

        "result_accuracy_percent": (
            correct_runs / len(runs) * 100
        ),

        "mean_latency_ms": mean(latencies),

        "median_latency_ms": median(latencies),

        "minimum_latency_ms": min(latencies),

        "maximum_latency_ms": max(latencies),

        "sample_p95_latency_ms": float(
            np.percentile(latencies, 95)
        ),

        "total_llm_calls": total_calls,

        "average_llm_calls_per_query": (
            total_calls / len(runs)
        ),

        "total_reported_tokens": total_tokens,

        "average_reported_tokens_per_query": (
            total_tokens / len(runs)
        ),

        "llm_free_runs": llm_free_runs,

        "llm_free_rate_percent": (
            llm_free_runs / len(runs) * 100
        ),

        "complete_token_accounting": complete_usage,

        "benchmark_passed": passed

    }


# =========================================
# SAVE BENCHMARK REPORT
# =========================================

def save_report(report, phase):

    directory = (

        Path(__file__).resolve().parent

        / "results"

    )

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    report_path = (

        directory

        / f"llm_{phase}_{timestamp}.json"

    )

    report_path.write_text(

        json.dumps(report, indent=4),

        encoding="utf-8"

    )

    return report_path


# =========================================
# MAIN BENCHMARK
# =========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(

        "--phase",

        choices=["baseline", "optimized"],

        required=True

    )

    args = parser.parse_args()

    print("=" * 65)

    print("QUERYMIND AI - LLM OPTIMIZATION BENCHMARK")

    print("Phase:", args.phase)

    print("Repetitions per query:", REPETITIONS)

    print("=" * 65)

    print("\nInitializing workflow...")

    graph = workflow_manager.get_graph()

    # Warm up the graph, embedding model
    # and database connection.

    print("\nWarming up workflow...")

    warmup = graph.invoke({

        "question": "Count customers"

    })

    if warmup.get("status") != "executed":

        raise RuntimeError(
            "Workflow warmup failed."
        )

    references = {

        name: get_reference_results(test_case)

        for name, test_case in TEST_CASES.items()

    }

    results = {

        name: []

        for name in TEST_CASES

    }

    for iteration in range(REPETITIONS):

        print(
            f"\nREPETITION {iteration + 1}/{REPETITIONS}"
        )

        names = list(TEST_CASES)

        # Alternate execution order.

        if iteration % 2 != 0:

            names.reverse()

        for name in names:

            test_case = TEST_CASES[name]

            result = benchmark_query(

                graph,

                test_case,

                references[name]

            )

            results[name].append(result)

            print("\nQuestion:", test_case["question"])

            print("Status:", result["status"])

            print(
                "Latency:",
                round(result["graph_latency_ms"], 4),
                "ms"
            )

            print(
                "LLM calls:",
                result["llm_usage"]["attempted_calls"]
            )

            print(
                "Reported tokens:",
                result["llm_usage"]["total_tokens"]
            )

            print(
                "Correct result:",
                result["result_correct"]
            )

            print(
                "Complete token accounting:",
                result["complete_token_accounting"]
            )

    summaries = {

        name: summarize_runs(runs)

        for name, runs in results.items()

    }

    report = {

        "phase": args.phase,

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "llm_model": settings.NVIDIA_MODEL,

        "environment": {

            "python": platform.python_version(),

            "operating_system": platform.system(),

            "processor": platform.processor()

        },

        "summaries": summaries,

        "runs": results

    }

    report_path = save_report(
        report,
        args.phase
    )

    print("\n" + "=" * 65)

    print("FINAL BENCHMARK SUMMARY")

    print("=" * 65)

    print(
        json.dumps(summaries, indent=4)
    )

    print("\nReport saved to:")

    print(report_path)

    if not all(

        summary["benchmark_passed"]

        for summary in summaries.values()

    ):

        raise SystemExit(1)


if __name__ == "__main__":

    main()
