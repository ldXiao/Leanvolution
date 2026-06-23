"""API smoke tests with graph queries and embedder stubbed out."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from leanvolution.api import app as app_module

_DECL = {
    "name": "Nat.add_comm",
    "kind": "theorem",
    "signature": "∀ (n m : ℕ), n + m = m + n",
    "docstring": None,
    "module": "Mathlib.Data.Nat.Basic",
    "file": None,
    "line": None,
    "isProp": True,
}


class _FakeEmbedder:
    dim = 3

    def encode(self, texts):
        return [[0.1, 0.2, 0.3] for _ in texts]


@pytest.fixture
def client(monkeypatch):
    # Replace the cached singletons with stubs.
    monkeypatch.setattr(app_module, "_client", lambda: object())
    monkeypatch.setattr(app_module, "_embedder", lambda: _FakeEmbedder())

    q = app_module.queries
    monkeypatch.setattr(q, "get_declaration", lambda c, name: _DECL if name == _DECL["name"] else None)
    monkeypatch.setattr(q, "get_dependencies", lambda c, name, depth=1: [{**_DECL, "name": "Nat.add_zero"}])
    monkeypatch.setattr(q, "get_dependents", lambda c, name, depth=1: [])
    monkeypatch.setattr(q, "vector_search", lambda c, emb, limit=10: [{**_DECL, "score": 0.99}])
    monkeypatch.setattr(q, "text_search", lambda c, query, limit=10: [_DECL])

    return TestClient(app_module.create_app())


def test_get_declaration_found(client):
    resp = client.get("/decl/Nat.add_comm")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Nat.add_comm"


def test_get_declaration_missing(client):
    resp = client.get("/decl/Does.Not.Exist")
    assert resp.status_code == 404


def test_dependencies(client):
    resp = client.get("/decl/Nat.add_comm/dependencies", params={"depth": 2})
    assert resp.status_code == 200
    body = resp.json()
    assert body["depth"] == 2
    assert body["dependencies"][0]["name"] == "Nat.add_zero"


def test_semantic_search(client):
    resp = client.get("/search", params={"q": "commutativity of addition"})
    assert resp.status_code == 200
    assert resp.json()["results"][0]["name"] == "Nat.add_comm"


def test_hybrid_search_dedup(client):
    resp = client.get("/search/hybrid", params={"q": "add"})
    assert resp.status_code == 200
    names = [r["name"] for r in resp.json()["results"]]
    # vector + text both return add_comm; hybrid must not duplicate it.
    assert names.count("Nat.add_comm") == 1
