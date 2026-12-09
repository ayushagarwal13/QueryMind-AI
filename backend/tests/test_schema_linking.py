import pytest

from app.db.join_graph import (
    create_join_graph,
    find_join_path,
    discover_required_joins
)

from app.agents.schema_linker import link_schema

from app.schemas.query_understanding import QueryUnderstanding
from app.rag.metadata_documents import MetadataDocument
from app.rag.rank_fusion import FusedResult
from app.rag.hybrid_retriever import HybridRetrievalResult


def make_foreign_key(column, table, target_column):

    return {
        "columns": [column],
        "referenced_schema": "public",
        "referenced_table": table,
        "referenced_columns": [target_column]
    }


def make_table(name, columns, foreign_keys=None):

    return {
        "table_name": name,
        "columns": [
            {"column_name": column}
            for column in columns
        ],
        "foreign_keys": foreign_keys or []
    }


@pytest.fixture
def database_schema():

    return {
        "schema_name": "public",
        "tables": [
            make_table(
                "customers",
                ["customer_id", "city"]
            ),
            make_table(
                "orders",
                ["order_id", "customer_id", "order_date"],
                [
                    make_foreign_key(
                        "customer_id",
                        "customers",
                        "customer_id"
                    )
                ]
            ),
            make_table(
                "payments",
                ["payment_id", "order_id", "amount"],
                [
                    make_foreign_key(
                        "order_id",
                        "orders",
                        "order_id"
                    )
                ]
            ),
            make_table(
                "products",
                ["product_id", "product_name"]
            ),
            make_table(
                "order_items",
                ["order_id", "product_id"],
                [
                    make_foreign_key(
                        "order_id",
                        "orders",
                        "order_id"
                    ),
                    make_foreign_key(
                        "product_id",
                        "products",
                        "product_id"
                    )
                ]
            )
        ]
    }


@pytest.fixture
def graph(database_schema):

    return create_join_graph(database_schema)


def make_retrieval_result(table, column):

    document = MetadataDocument(
        document_id=f"column:public.{table}.{column}",
        document_type="column",
        schema_name="public",
        table_name=table,
        column_name=column,
        content=f"{table} {column}"
    )

    return FusedResult(
        document=document,
        score=0.03,
        rank=1
    )


def make_retrieval(results, status="retrieved"):

    return HybridRetrievalResult(
        query_understanding=QueryUnderstanding(
            original_query="Show customer information",
            operation="read"
        ),
        status=status,
        results=results
    )


def test_graph_creation(graph):

    assert graph.number_of_nodes() == 5
    assert graph.number_of_edges() == 4


def test_direct_join(graph):

    joins = find_join_path(
        graph,
        "public.customers",
        "public.orders"
    )

    assert len(joins) == 1
    assert joins[0]["source_columns"] == ["customer_id"]
    assert joins[0]["target_columns"] == ["customer_id"]


def test_reverse_join(graph):

    forward = find_join_path(
        graph,
        "public.customers",
        "public.orders"
    )

    reverse = find_join_path(
        graph,
        "public.orders",
        "public.customers"
    )

    assert forward == reverse


def test_multi_hop_join(graph):

    joins = find_join_path(
        graph,
        "public.customers",
        "public.payments"
    )

    assert len(joins) == 2

    assert joins[0]["source_table"] == "public.orders"
    assert joins[1]["source_table"] == "public.payments"


def test_single_table(graph):

    joins = discover_required_joins(
        graph,
        ["public.customers"]
    )

    assert joins == []


def test_duplicate_join_removal(graph):

    joins = discover_required_joins(
        graph,
        [
            "public.customers",
            "public.orders",
            "public.payments",
            "public.payments"
        ]
    )

    assert len(joins) == 2


def test_unknown_table(graph):

    with pytest.raises(ValueError, match="Unknown table"):

        find_join_path(
            graph,
            "public.customers",
            "public.unknown"
        )


def test_disconnected_table(graph):

    graph.add_node("public.employees")

    with pytest.raises(ValueError, match="No join path"):

        find_join_path(
            graph,
            "public.customers",
            "public.employees"
        )


def test_ambiguous_join_path(graph):

    graph.add_node("public.alternative")

    graph.add_edge(
        "public.customers",
        "public.alternative"
    )

    graph.add_edge(
        "public.alternative",
        "public.payments"
    )

    with pytest.raises(
        ValueError,
        match="Multiple shortest join paths"
    ):

        find_join_path(
            graph,
            "public.customers",
            "public.payments"
        )


def test_ambiguous_foreign_keys(graph):

    relationships = graph[
        "public.customers"
    ]["public.orders"]["foreign_keys"]

    relationships.append({
        "source_table": "public.orders",
        "source_columns": ["billing_customer_id"],
        "target_table": "public.customers",
        "target_columns": ["customer_id"]
    })

    with pytest.raises(
        ValueError,
        match="Ambiguous foreign key"
    ):

        find_join_path(
            graph,
            "public.customers",
            "public.orders"
        )


def test_schema_linking(database_schema):

    retrieval = make_retrieval([
        make_retrieval_result("customers", "city"),
        make_retrieval_result("customers", "city"),
        make_retrieval_result("payments", "amount")
    ])

    result = link_schema(
        retrieval,
        database_schema
    )

    assert result.candidate_tables == [
        "public.customers",
        "public.payments"
    ]

    assert result.candidate_columns == [
        "public.customers.city",
        "public.payments.amount"
    ]

    assert len(result.table_metadata) == 2


def test_invalid_column(database_schema):

    retrieval = make_retrieval([
        make_retrieval_result(
            "customers",
            "unknown_column"
        )
    ])

    with pytest.raises(
        ValueError,
        match="Retrieved unknown column"
    ):

        link_schema(retrieval, database_schema)


def test_invalid_retrieved_table(database_schema):

    retrieval = make_retrieval([
        make_retrieval_result(
            "unknown_table",
            "unknown_column"
        )
    ])

    with pytest.raises(
        ValueError,
        match="Retrieved unknown table"
    ):

        link_schema(retrieval, database_schema)


def test_clarification_handling(database_schema):

    retrieval = make_retrieval(
        [],
        status="clarification_required"
    )

    result = link_schema(
        retrieval,
        database_schema
    )

    assert result.candidate_tables == []
    assert result.candidate_columns == []
    assert result.table_metadata == {}
