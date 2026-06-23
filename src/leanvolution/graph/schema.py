"""Neo4j constraints and indexes, including the vector index for embeddings."""

from __future__ import annotations

from leanvolution.graph.client import Neo4jClient

VECTOR_INDEX_NAME = "declaration_embedding"

# Uniqueness + lookup constraints. `IF NOT EXISTS` keeps this idempotent.
_CONSTRAINTS = [
    "CREATE CONSTRAINT declaration_name IF NOT EXISTS "
    "FOR (d:Declaration) REQUIRE d.name IS UNIQUE",
    "CREATE CONSTRAINT module_name IF NOT EXISTS "
    "FOR (m:Module) REQUIRE m.name IS UNIQUE",
]

# Property indexes that speed up common filters.
_INDEXES = [
    "CREATE INDEX declaration_kind IF NOT EXISTS FOR (d:Declaration) ON (d.kind)",
    "CREATE INDEX declaration_module IF NOT EXISTS FOR (d:Declaration) ON (d.module)",
]


def apply_schema(client: Neo4jClient) -> None:
    """Create constraints, property indexes, and the vector index (idempotent)."""
    for stmt in _CONSTRAINTS + _INDEXES:
        client.run(stmt)
    _create_vector_index(client)


def _create_vector_index(client: Neo4jClient) -> None:
    """Create the native Neo4j 5 vector index over Declaration.embedding.

    Dimension comes from settings so it matches the embedding model.
    """
    dim = client.settings.embedding_dim
    client.run(
        f"""
        CREATE VECTOR INDEX {VECTOR_INDEX_NAME} IF NOT EXISTS
        FOR (d:Declaration) ON (d.embedding)
        OPTIONS {{ indexConfig: {{
            `vector.dimensions`: $dim,
            `vector.similarity_function`: 'cosine'
        }} }}
        """,
        dim=dim,
    )
