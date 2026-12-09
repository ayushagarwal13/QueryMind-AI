import time

from app.agents.query_understanding_engine import understand_query
from app.agents.exceptions import QueryUnderstandingError


questions = [
    "Show all customers",
    "Count customers in each city",
    "Show top 10 products by sales",
    "Show bottom 5 cities by revenue in 2024",
    "Compare revenue in 2024 and 2025",
    "Show monthly revenue trends in 2025",
    "Show customers from Lucknow",
    "Show top 5 cities",
    "Show data",
    "Delete all customers",
    "Please update all product prices",
    ""
]


for index, question in enumerate(questions, start=1):

    print("\n" + "=" * 60)
    print(f"TEST {index}: {question!r}")

    start = time.perf_counter()

    try:

        result = understand_query(question)

        print(result.model_dump_json(indent=2))

    except QueryUnderstandingError as error:

        print(f"Error: {type(error).__name__}")
        print(f"Message: {error}")

    finally:

        latency = time.perf_counter() - start

        print(f"Latency: {latency:.4f} seconds")
