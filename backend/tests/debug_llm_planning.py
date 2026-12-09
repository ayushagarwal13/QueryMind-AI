import time
import traceback

from app.db.schema_inspector import get_database_schema

from app.rag.metadata_documents import (
    create_metadata_documents
)

from app.rag.hybrid_retriever import HybridRetriever

from app.agents.query_understanding_engine import (
    understand_query
)

from app.agents.schema_linker import link_schema

from app.agents.planning_prompt import (
    build_planning_prompt
)

from app.schemas.query_plan import LLMPlanningResponse

from app.llm.nvidia_client import generate_response


def main():

    question = "Show products with price above 500"

    database_schema = get_database_schema()

    documents = create_metadata_documents(
        database_schema
    )

    retriever = HybridRetriever(documents)

    understanding = understand_query(question)

    print("\nNODE 1 OUTPUT:")

    print(
        understanding.model_dump_json(indent=2)
    )

    retrieval = retriever.retrieve(understanding)

    linked_schema = link_schema(
        retrieval,
        database_schema
    )

    print("\nCANDIDATE TABLES:")

    print(linked_schema.candidate_tables)

    prompt = build_planning_prompt(
        understanding,
        linked_schema
    )

    print("\nPROMPT LENGTH:", len(prompt))

    print("\nCALLING LLM FOR QUERY PLANNING")

    start = time.perf_counter()

    try:

        response = generate_response(
            prompt,
            temperature=0,
            max_tokens=2048,
            enable_thinking=False
        )

    except Exception as error:

        print("\nLLM GENERATION ERROR:")

        print(type(error).__name__)

        print(str(error))

        traceback.print_exc()

        return

    print(
        "\nLLM LATENCY:",
        round(time.perf_counter() - start, 4),
        "seconds"
    )

    print("\nRAW LLM RESPONSE:")

    print(response)

    print("\nVALIDATING RESPONSE")

    try:

        parsed_response = (
            LLMPlanningResponse.model_validate_json(
                response
            )
        )

    except Exception as error:

        print("\nVALIDATION ERROR:")

        print(type(error).__name__)

        print(str(error))

        traceback.print_exc()

        return

    print("\nVALIDATED RESPONSE:")

    print(
        parsed_response.model_dump_json(indent=2)
    )

    print("\nLLM RESPONSE VALIDATION PASSED")


if __name__ == "__main__":

    main()
