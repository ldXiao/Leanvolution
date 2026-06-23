"""Read queries backing the API: lookups, dependency traversal, vector search."""

from __future__ import annotations

from typing import Any

from leanvolution.graph.client import Neo4jClient
from leanvolution.graph.schema import VECTOR_INDEX_NAME

_DECL_RETURN = (
    "d.name AS name, d.kind AS kind, d.signature AS signature, "
    "d.docstring AS docstring, d.module AS module, d.file AS file, "
    "d.line AS line, d.isProp AS isProp"
)


def get_declaration(client: Neo4jClient, name: str) -> dict[str, Any] | None:
    rows = client.run(
        f"MATCH (d:Declaration {{name: $name}}) RETURN {_DECL_RETURN}", name=name
    )
    return rows[0] if rows else None


def get_dependencies(
    client: Neo4jClient, name: str, *, depth: int = 1
) -> list[dict[str, Any]]:
    """Declarations that `name` (transitively) DEPENDS_ON, up to `depth` hops."""
    depth = max(1, min(depth, 10))
    return client.run(
        f"""
        MATCH (d:Declaration {{name: $name}})-[:DEPENDS_ON*1..{depth}]->(p:Declaration)
        WITH DISTINCT p AS d
        RETURN {_DECL_RETURN}
        ORDER BY name
        """,
        name=name,
    )


def get_dependents(
    client: Neo4jClient, name: str, *, depth: int = 1
) -> list[dict[str, Any]]:
    """Declarations that (transitively) DEPEND_ON `name`, up to `depth` hops."""
    depth = max(1, min(depth, 10))
    return client.run(
        f"""
        MATCH (d:Declaration {{name: $name}})<-[:DEPENDS_ON*1..{depth}]-(p:Declaration)
        WITH DISTINCT p AS d
        RETURN {_DECL_RETURN}
        ORDER BY name
        """,
        name=name,
    )


def vector_search(
    client: Neo4jClient, embedding: list[float], *, limit: int = 10
) -> list[dict[str, Any]]:
    """Approximate-nearest-neighbour search over Declaration embeddings."""
    return client.run(
        f"""
        CALL db.index.vector.queryNodes($index, $limit, $embedding)
        YIELD node AS d, score
        RETURN {_DECL_RETURN}, score
        ORDER BY score DESC
        """,
        index=VECTOR_INDEX_NAME,
        limit=limit,
        embedding=embedding,
    )


def text_search(
    client: Neo4jClient, query: str, *, limit: int = 10
) -> list[dict[str, Any]]:
    """Substring fallback over name/signature for when embeddings are absent."""
    return client.run(
        f"""
        MATCH (d:Declaration)
        WHERE toLower(d.name) CONTAINS toLower($q)
           OR toLower(d.signature) CONTAINS toLower($q)
        RETURN {_DECL_RETURN}
        LIMIT $limit
        """,
        q=query,
        limit=limit,
    )


def counts(client: Neo4jClient) -> dict[str, int]:
    """Summary counts for health/verification."""
    rows = client.run(
        """
        MATCH (d:Declaration) WITH count(d) AS declarations
        MATCH (m:Module) WITH declarations, count(m) AS modules
        OPTIONAL MATCH (:Declaration)-[r:DEPENDS_ON]->(:Declaration)
        RETURN declarations, modules, count(r) AS dependencies
        """
    )
    return rows[0] if rows else {"declarations": 0, "modules": 0, "dependencies": 0}
