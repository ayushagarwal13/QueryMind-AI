from langgraph.graph import (
    StateGraph,
    START,
    END
)

from app.agents.workflow_state import (
    WorkflowState,
    WorkflowInput
)

from app.agents.workflow_nodes import (
    create_workflow_nodes
)


NODE_SEQUENCE = [
    "understanding",
    "retrieval",
    "schema_linking",
    "planning",
    "generation",
    "validation",
    "decision",
    "execution"
]


def route_after_node(state: WorkflowState):

    if state.get("status") == "running":

        return "continue"

    return "stop"


def build_workflow(
    database_schema,
    retriever
):

    workflow = StateGraph(
        WorkflowState,
        input_schema=WorkflowInput
    )

    nodes = create_workflow_nodes(
        database_schema,
        retriever
    )

    for name in NODE_SEQUENCE:

        workflow.add_node(
            name,
            nodes[name]
        )

    workflow.add_edge(
        START,
        NODE_SEQUENCE[0]
    )

    for current, following in zip(
        NODE_SEQUENCE,
        NODE_SEQUENCE[1:]
    ):

        workflow.add_conditional_edges(
            current,
            route_after_node,
            {
                "continue": following,
                "stop": END
            }
        )

    workflow.add_edge(
        "execution",
        END
    )

    return workflow.compile()
