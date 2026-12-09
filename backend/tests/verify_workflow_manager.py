import time
import json

from app.agents.workflow_manager import (
    workflow_manager
)


def main():

    print("INITIALIZING WORKFLOW")

    start = time.perf_counter()

    graph1 = workflow_manager.get_graph()

    initialization_time = (
        time.perf_counter() - start
    ) * 1000

    print(
        f"Initialization latency: "
        f"{initialization_time:.4f} ms"
    )

    print("\nWORKFLOW STATUS:")

    print(
        json.dumps(
            workflow_manager.get_status(),
            indent=2
        )
    )

    # Verify cached graph reuse.

    start = time.perf_counter()

    graph2 = workflow_manager.get_graph()

    reuse_time = (
        time.perf_counter() - start
    ) * 1000

    assert graph1 is graph2

    print("\nGraph reuse: PASSED")

    print(
        f"Cached graph access latency: "
        f"{reuse_time:.4f} ms"
    )

    # Verify unchanged schema refresh.

    changed = workflow_manager.refresh()

    assert changed is False

    graph3 = workflow_manager.get_graph()

    assert graph3 is graph1

    print("Unchanged schema refresh: PASSED")

    # Execute a valid question.

    result = graph3.invoke({
        "question": "Count customers"
    })

    assert result["status"] == "executed"

    assert result["execution"].rows[0][
        "total_customers"
    ] == 5000

    print(
        "\nCustomer count:",
        result["execution"].rows[0]
    )

    # Verify independent request state.

    rejected = graph3.invoke({
        "question": "Delete all customers"
    })

    assert rejected["status"] == "rejected"

    assert rejected["trace"] == [
        "understanding"
    ]

    assert "execution" not in rejected

    print("Request state isolation: PASSED")

    print(
        "\nALL WORKFLOW MANAGER CHECKS PASSED"
    )


if __name__ == "__main__":

    main()
