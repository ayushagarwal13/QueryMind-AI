import json

from app.db.schema_inspector import get_database_schema

from app.db.join_graph import (
    create_join_graph,
    find_join_path,
    discover_required_joins
)

from app.rag.metadata_documents import (
    create_metadata_documents
)

from app.rag.hybrid_retriever import HybridRetriever

from app.agents.query_understanding_engine import (
    understand_query
)

from app.agents.schema_linker import link_schema


def main():

    database_schema = get_database_schema()

    graph = create_join_graph(database_schema)

    print("\nDATABASE RELATIONSHIP GRAPH")

    print("Total tables:", graph.number_of_nodes())

    print("Total relationships:", graph.number_of_edges())

    print("\nGRAPH EDGES:")

    for source, target in graph.edges():

        print(source, "<-->", target)

    print("\nTEST 1: DIRECT JOIN")

    direct_path = find_join_path(
        graph,
        "public.customers",
        "public.orders"
    )

    print(json.dumps(direct_path, indent=2))

    assert len(direct_path) == 1

    print("\nTEST 2: MULTI-HOP JOIN")

    multi_hop_path = find_join_path(
        graph,
        "public.customers",
        "public.payments"
    )

    print(json.dumps(multi_hop_path, indent=2))

    assert len(multi_hop_path) == 2

    print("\nTEST 3: SINGLE TABLE")

    single_table_joins = discover_required_joins(
        graph,
        ["public.customers"]
    )

    print("Required joins:", single_table_joins)

    assert single_table_joins == []

    print("\nINITIALIZING HYBRID RETRIEVER")

    documents = create_metadata_documents(
        database_schema
    )

    retriever = HybridRetriever(documents)

    question = "Show total revenue by city in 2025"

    print("\nTEST 4: NODE 1 + NODE 2 + NODE 3")

    print("Question:", question)

    understanding = understand_query(question)

    retrieval = retriever.retrieve(understanding)

    linked_schema = link_schema(
        retrieval,
        database_schema
    )

    print("\nCANDIDATE TABLES:")

    for table in linked_schema.candidate_tables:

        print(table)

    print("\nCANDIDATE COLUMNS:")

    for column in linked_schema.candidate_columns:

        print(column)

    required_tables = [
        "public.customers",
        "public.orders",
        "public.payments"
    ]

    assert set(required_tables).issubset(
        linked_schema.candidate_tables
    )

    print("\nREQUIRED JOIN RELATIONSHIPS:")

    joins = discover_required_joins(
        graph,
        required_tables
    )

    print(json.dumps(joins, indent=2))

    assert len(joins) == 2

    print("\nALL SCHEMA LINKING CHECKS PASSED")


if __name__ == "__main__":

    main()
