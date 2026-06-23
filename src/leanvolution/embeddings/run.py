"""Compute embeddings for Declaration nodes and write them back to Neo4j."""

from __future__ import annotations

from leanvolution.embeddings.embedder import Embedder
from leanvolution.graph.client import Neo4jClient

_FETCH_PENDING = """
MATCH (d:Declaration)
WHERE d.embedding IS NULL
RETURN d.name AS name, d.signature AS signature, d.docstring AS docstring
LIMIT $limit
"""

_WRITE_EMBEDDINGS = """
UNWIND $rows AS row
MATCH (d:Declaration {name: row.name})
CALL db.create.setNodeVectorProperty(d, 'embedding', row.embedding)
"""


def _embedding_text(name: str, signature: str | None, docstring: str | None) -> str:
    parts = [f"{name} : {(signature or '').strip()}".strip()]
    if docstring:
        parts.append(docstring.strip())
    return "\n".join(p for p in parts if p)


def embed_declarations(
    client: Neo4jClient,
    embedder: Embedder,
    *,
    batch_size: int = 256,
    reembed: bool = False,
) -> int:
    """Embed declarations missing an embedding (or all, if `reembed`).

    Returns the number of declarations embedded.
    """
    if reembed:
        client.run("MATCH (d:Declaration) REMOVE d.embedding")

    total = 0
    while True:
        pending = client.run(_FETCH_PENDING, limit=batch_size)
        if not pending:
            break
        texts = [
            _embedding_text(r["name"], r.get("signature"), r.get("docstring"))
            for r in pending
        ]
        vectors = embedder.encode(texts)
        rows = [
            {"name": r["name"], "embedding": vec}
            for r, vec in zip(pending, vectors, strict=True)
        ]
        client.write_batches(_WRITE_EMBEDDINGS, [rows])
        total += len(rows)
        if len(pending) < batch_size:
            break
    return total
