"""Ingest tests using a fake Neo4j client (no database required)."""

from __future__ import annotations

from leanvolution.config import Settings
from leanvolution.extraction.normalize import build_result
from leanvolution.graph.ingest import ingest_result
from tests.fixtures import RAW_DECLARATIONS


class FakeClient:
    """Captures Cypher statements and batched rows instead of hitting Neo4j."""

    def __init__(self) -> None:
        self.settings = Settings(embedding_dim=768)
        self.run_calls: list[str] = []
        self.batches: dict[str, list[dict]] = {}

    def run(self, cypher: str, **params) -> list[dict]:
        self.run_calls.append(cypher)
        return []

    def write_batches(self, cypher: str, batches) -> int:
        rows = [r for batch in batches for r in batch]
        self.batches[cypher.strip()] = rows
        return len(rows)


def test_ingest_applies_schema_and_loads_counts():
    result = build_result(RAW_DECLARATIONS)
    client = FakeClient()

    counts = ingest_result(client, result)

    # Schema applied (constraints + vector index issued via run()).
    assert any("VECTOR INDEX" in c for c in client.run_calls)
    assert any("CONSTRAINT declaration_name" in c for c in client.run_calls)

    assert counts["declarations"] == 4
    assert counts["depends_on"] == len(result.dependencies)
    assert counts["modules"] == len(result.modules)
    # Every declaration with a module produces an IN_MODULE row.
    assert counts["in_module"] == sum(1 for d in result.declarations if d.module)


def test_declaration_rows_carry_expected_fields():
    result = build_result(RAW_DECLARATIONS)
    client = FakeClient()
    ingest_result(client, result)

    decl_cypher = next(c for c in client.batches if "MERGE (d:Declaration" in c)
    rows = client.batches[decl_cypher]
    add_comm = next(r for r in rows if r["name"] == "Nat.add_comm")
    assert add_comm["is_prop"] is True
    assert add_comm["module"] == "Mathlib.Data.Nat.Basic"
    assert add_comm["kind"] == "theorem"
