"""FastAPI app exposing graph lookups and semantic / hybrid search.

This is the surface that future NL↔Lean translation will build on: given a
natural-language query it returns the most relevant mathlib declarations and
their dependency structure.
"""

from __future__ import annotations

from functools import lru_cache

from fastapi import FastAPI, HTTPException, Query

from leanvolution.config import get_settings
from leanvolution.embeddings.embedder import Embedder, get_embedder
from leanvolution.graph import queries
from leanvolution.graph.client import Neo4jClient, get_client


@lru_cache(maxsize=1)
def _client() -> Neo4jClient:
    return get_client()


@lru_cache(maxsize=1)
def _embedder() -> Embedder:
    return get_embedder()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Leanvolution",
        version="0.1.0",
        description="Knowledge graph of mathlib4 theorems and dependencies.",
    )

    @app.get("/health")
    def health() -> dict:
        client = _client()
        client.verify_connectivity()
        return {"status": "ok", "graph": queries.counts(client)}

    @app.get("/decl/{name}")
    def declaration(name: str) -> dict:
        decl = queries.get_declaration(_client(), name)
        if decl is None:
            raise HTTPException(status_code=404, detail=f"Unknown declaration: {name}")
        return decl

    @app.get("/decl/{name}/dependencies")
    def dependencies(name: str, depth: int = Query(1, ge=1, le=10)) -> dict:
        client = _client()
        if queries.get_declaration(client, name) is None:
            raise HTTPException(status_code=404, detail=f"Unknown declaration: {name}")
        return {"name": name, "depth": depth, "dependencies": queries.get_dependencies(client, name, depth=depth)}

    @app.get("/decl/{name}/dependents")
    def dependents(name: str, depth: int = Query(1, ge=1, le=10)) -> dict:
        client = _client()
        if queries.get_declaration(client, name) is None:
            raise HTTPException(status_code=404, detail=f"Unknown declaration: {name}")
        return {"name": name, "depth": depth, "dependents": queries.get_dependents(client, name, depth=depth)}

    @app.get("/search")
    def search(
        q: str = Query(..., min_length=1),
        limit: int = Query(10, ge=1, le=100),
    ) -> dict:
        """Semantic search over declaration statements."""
        embedding = _embedder().encode([q])[0]
        results = queries.vector_search(_client(), embedding, limit=limit)
        return {"query": q, "results": results}

    @app.get("/search/text")
    def search_text(
        q: str = Query(..., min_length=1),
        limit: int = Query(10, ge=1, le=100),
    ) -> dict:
        """Substring search — works without embeddings populated."""
        return {"query": q, "results": queries.text_search(_client(), q, limit=limit)}

    @app.get("/search/hybrid")
    def search_hybrid(
        q: str = Query(..., min_length=1),
        limit: int = Query(10, ge=1, le=100),
    ) -> dict:
        """Combine semantic and substring results, semantic first, de-duplicated."""
        client = _client()
        embedding = _embedder().encode([q])[0]
        semantic = queries.vector_search(client, embedding, limit=limit)
        textual = queries.text_search(client, q, limit=limit)
        seen = {r["name"] for r in semantic}
        merged = semantic + [r for r in textual if r["name"] not in seen]
        return {"query": q, "results": merged[:limit]}

    return app


app = create_app()
