import json

import platform

from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import numpy as np

from app.rag.embedding_service import (
    MODEL_NAME,
    get_embedding_model,
    generate_embeddings
)


# =========================================
# BENCHMARK CONFIGURATION
# =========================================

REPETITIONS = 5

CACHE_ACCESS_REPETITIONS = 10000


DOCUMENTS = [

    "Customers table stores customer information.",
    "Customer ID is the primary key.",
    "Customer name stores the full name.",
    "City represents the customer location.",
    "Region represents the geographical region.",
    "Signup date stores customer registration date.",

    "Products table stores product information.",
    "Product ID is the primary key.",
    "Product name identifies a product.",
    "Category represents the product category.",
    "Unit price stores the product selling price.",

    "Orders table stores customer orders.",
    "Order ID is the primary key.",
    "Customer ID links orders to customers.",
    "Order date represents the purchase date.",
    "Order status represents the order state.",

    "Order items table stores ordered products.",
    "Order item ID is the primary key.",
    "Order ID links items to orders.",
    "Product ID links items to products.",
    "Quantity represents purchased units.",
    "Unit price represents the item price.",

    "Payments table stores payment information.",
    "Payment ID is the primary key.",
    "Order ID links payments to orders.",
    "Payment date stores the transaction date.",
    "Payment method represents the payment channel.",
    "Payment status represents the transaction state.",
    "Amount stores the payment value.",

    "Revenue is calculated from successful payments.",
    "Customers can be grouped by city.",
    "Orders can be filtered by purchase year."

]


# =========================================
# MODEL LOADING BENCHMARK
# =========================================

def benchmark_model_loading():

    get_embedding_model.cache_clear()

    start = perf_counter()

    model = get_embedding_model()

    cold_load_ms = (
        perf_counter() - start
    ) * 1000

    start = perf_counter()

    same_instance = True

    for _ in range(CACHE_ACCESS_REPETITIONS):

        cached_model = get_embedding_model()

        if cached_model is not model:

            same_instance = False

    cached_total_ms = (
        perf_counter() - start
    ) * 1000

    cached_access_ms = (
        cached_total_ms / CACHE_ACCESS_REPETITIONS
    )

    assert same_instance

    return {

        "cold_model_load_ms": cold_load_ms,

        "cached_access_ms": cached_access_ms,

        "cache_access_speedup": (
            cold_load_ms / cached_access_ms
        ),

        "cache_hits": (
            get_embedding_model.cache_info().hits
        ),

        "same_model_instance": same_instance

    }


# =========================================
# INDIVIDUAL EMBEDDING GENERATION
# =========================================

def encode_individually():

    start = perf_counter()

    embeddings = np.concatenate(

        [
            generate_embeddings([document])
            for document in DOCUMENTS
        ],

        axis=0

    )

    elapsed_ms = (
        perf_counter() - start
    ) * 1000

    return embeddings, elapsed_ms


# =========================================
# BATCH EMBEDDING GENERATION
# =========================================

def encode_batch():

    start = perf_counter()

    embeddings = generate_embeddings(
        DOCUMENTS
    )

    elapsed_ms = (
        perf_counter() - start
    ) * 1000

    return embeddings, elapsed_ms


# =========================================
# EMBEDDING CONSISTENCY VALIDATION
# =========================================

def validate_embeddings(
    individual_embeddings,
    batch_embeddings
):

    assert (
        individual_embeddings.shape
        == batch_embeddings.shape
    )

    assert np.isfinite(
        individual_embeddings
    ).all()

    assert np.isfinite(
        batch_embeddings
    ).all()

    individual_norms = np.linalg.norm(

        individual_embeddings,

        axis=1

    )

    batch_norms = np.linalg.norm(

        batch_embeddings,

        axis=1

    )

    cosine_similarity = (

        np.sum(

            individual_embeddings * batch_embeddings,

            axis=1

        )

        / (individual_norms * batch_norms)

    )

    cosine_similarity = np.clip(
        cosine_similarity,
        -1.0,
        1.0
    )

    maximum_difference = np.max(

        np.abs(
            individual_embeddings - batch_embeddings
        )

    )

    normalized = (

        np.allclose(
            individual_norms,
            1.0,
            atol=1e-5
        )

        and

        np.allclose(
            batch_norms,
            1.0,
            atol=1e-5
        )

    )

    assert normalized

    assert float(
        np.min(cosine_similarity)
    ) >= 0.9999

    return {

        "embedding_dimension": int(
            batch_embeddings.shape[1]
        ),

        "embedding_count": int(
            batch_embeddings.shape[0]
        ),

        "data_type": str(
            batch_embeddings.dtype
        ),

        "mean_cosine_similarity": float(
            np.mean(cosine_similarity)
        ),

        "minimum_cosine_similarity": float(
            np.min(cosine_similarity)
        ),

        "maximum_absolute_difference": float(
            maximum_difference
        ),

        "normalization_passed": bool(normalized)

    }


# =========================================
# REPEATED PERFORMANCE BENCHMARK
# =========================================

def benchmark_embedding_generation():

    print("\nWarming up model...")

    generate_embeddings(DOCUMENTS[:2])

    generate_embeddings(DOCUMENTS)

    individual_times = []

    batch_times = []

    consistency_results = []

    for iteration in range(REPETITIONS):

        print(
            f"\nRepetition {iteration + 1}/{REPETITIONS}"
        )

        # Alternate execution order to reduce
        # systematic timing bias.

        if iteration % 2 == 0:

            individual, individual_ms = (
                encode_individually()
            )

            batch, batch_ms = encode_batch()

        else:

            batch, batch_ms = encode_batch()

            individual, individual_ms = (
                encode_individually()
            )

        individual_times.append(individual_ms)

        batch_times.append(batch_ms)

        consistency_results.append(
            validate_embeddings(
                individual,
                batch
            )
        )

        print(
            f"Individual: {individual_ms:.4f} ms"
        )

        print(
            f"Batch: {batch_ms:.4f} ms"
        )

    individual_median = median(individual_times)

    batch_median = median(batch_times)

    document_count = len(DOCUMENTS)

    return {

        "documents_per_run": document_count,

        "repetitions": REPETITIONS,

        "individual_runs_ms": individual_times,

        "batch_runs_ms": batch_times,

        "individual_mean_ms": mean(
            individual_times
        ),

        "batch_mean_ms": mean(
            batch_times
        ),

        "individual_median_ms": individual_median,

        "batch_median_ms": batch_median,

        "batch_speedup": (
            individual_median / batch_median
        ),

        "batch_latency_reduction_percent": (

            (
                individual_median - batch_median
            )

            / individual_median

        ) * 100,

        "individual_documents_per_second": (

            document_count

            / (individual_median / 1000)

        ),

        "batch_documents_per_second": (

            document_count

            / (batch_median / 1000)

        ),

        "consistency": {

            "embedding_dimension": (
                consistency_results[0][
                    "embedding_dimension"
                ]
            ),

            "embedding_count": document_count,

            "data_type": (
                consistency_results[0]["data_type"]
            ),

            "minimum_cosine_similarity": min(

                result["minimum_cosine_similarity"]

                for result in consistency_results

            ),

            "maximum_absolute_difference": max(

                result["maximum_absolute_difference"]

                for result in consistency_results

            ),

            "normalization_passed": all(

                result["normalization_passed"]

                for result in consistency_results

            )

        }

    }


# =========================================
# SAVE BENCHMARK REPORT
# =========================================

def save_report(report):

    report_directory = (

        Path(__file__).resolve().parent

        / "reports"

    )

    report_directory.mkdir(

        parents=True,

        exist_ok=True

    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    report_path = (

        report_directory

        / f"embedding_benchmark_{timestamp}.json"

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

    print("=" * 60)

    print("QUERYMIND AI - EMBEDDING BENCHMARK")

    print("=" * 60)

    print("Model:", MODEL_NAME)

    print("Device: CPU")

    print("Documents:", len(DOCUMENTS))

    print("Repetitions:", REPETITIONS)

    loading_results = benchmark_model_loading()

    generation_results = (
        benchmark_embedding_generation()
    )

    report = {

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "model": MODEL_NAME,

        "device": "cpu",

        "environment": {

            "python": platform.python_version(),

            "operating_system": platform.system(),

            "processor": platform.processor()

        },

        "model_loading": loading_results,

        "embedding_generation": generation_results

    }

    print("\n" + "=" * 60)

    print("FINAL BENCHMARK RESULTS")

    print("=" * 60)

    print(
        json.dumps(report, indent=4)
    )

    report_path = save_report(report)

    print("\nReport saved to:")

    print(report_path)


if __name__ == "__main__":

    main()
