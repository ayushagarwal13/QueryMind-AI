import networkx as nx


def create_join_graph(
    database_schema: dict
) -> nx.Graph:

    graph = nx.Graph()

    schema_name = database_schema["schema_name"]

    for table in database_schema["tables"]:

        table_name = (
            f"{schema_name}.{table['table_name']}"
        )

        graph.add_node(table_name)

    for table in database_schema["tables"]:

        source_table = (
            f"{schema_name}.{table['table_name']}"
        )

        for foreign_key in table["foreign_keys"]:

            target_table = (
                f"{foreign_key['referenced_schema']}."
                f"{foreign_key['referenced_table']}"
            )

            if target_table not in graph:

                continue

            relationship = {
                "source_table": source_table,
                "source_columns": foreign_key["columns"],
                "target_table": target_table,
                "target_columns": (
                    foreign_key["referenced_columns"]
                )
            }

            if graph.has_edge(
                source_table,
                target_table
            ):

                graph[source_table][target_table][
                    "foreign_keys"
                ].append(relationship)

            else:

                graph.add_edge(
                    source_table,
                    target_table,
                    foreign_keys=[relationship]
                )

    return graph


def find_join_path(
    graph: nx.Graph,
    source_table: str,
    target_table: str
) -> list[dict]:

    if source_table not in graph:

        raise ValueError(
            f"Unknown table: {source_table}"
        )

    if target_table not in graph:

        raise ValueError(
            f"Unknown table: {target_table}"
        )

    try:

        paths = nx.all_shortest_paths(
            graph,
            source=source_table,
            target=target_table
        )

        path = next(paths)

        if next(paths, None) is not None:

            raise ValueError(
                "Multiple shortest join paths found."
            )

    except nx.NetworkXNoPath as error:

        raise ValueError(
            f"No join path between "
            f"{source_table} and {target_table}."
        ) from error

    joins = []

    for current, following in zip(
        path,
        path[1:]
    ):

        relationships = graph[current][following][
            "foreign_keys"
        ]

        if len(relationships) != 1:

            raise ValueError(
                f"Ambiguous foreign key relationship "
                f"between {current} and {following}."
            )

        joins.append(relationships[0])

    return joins


def discover_required_joins(
    graph: nx.Graph,
    required_tables: list[str]
) -> list[dict]:

    tables = list(dict.fromkeys(required_tables))

    for table in tables:

        if table not in graph:

            raise ValueError(
                f"Unknown table: {table}"
            )

    if len(tables) <= 1:

        return []

    root_table = tables[0]

    joins = {}

    for table in tables[1:]:

        path = find_join_path(
            graph,
            root_table,
            table
        )

        for relationship in path:

            key = tuple(sorted([
                relationship["source_table"],
                relationship["target_table"]
            ]))

            joins[key] = relationship

    return list(joins.values())
