"""Load a normalized `ExtractionResult` into Neo4j.

All writes use batched ``UNWIND $rows ... MERGE`` so ingest is idempotent on
declaration/module name and can be re-run after re-tracing.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from leanvolution.graph.client import Neo4jClient
from leanvolution.graph.schema import apply_schema
from leanvolution.models import ExtractionResult

BATCH_SIZE = 1000

_MERGE_DECLARATIONS = """
UNWIND $rows AS row
MERGE (d:Declaration {name: row.name})
SET d.kind = row.kind,
    d.signature = row.signature,
    d.docstring = row.docstring,
    d.module = row.module,
    d.file = row.file,
    d.line = row.line,
    d.isProp = row.is_prop
"""

_MERGE_MODULES = """
UNWIND $rows AS row
MERGE (m:Module {name: row.name})
"""

_MERGE_IN_MODULE = """
UNWIND $rows AS row
MATCH (d:Declaration {name: row.name})
MERGE (m:Module {name: row.module})
MERGE (d)-[:IN_MODULE]->(m)
"""

_MERGE_DEPENDS_ON = """
UNWIND $rows AS row
MATCH (s:Declaration {name: row.source})
MATCH (t:Declaration {name: row.target})
MERGE (s)-[:DEPENDS_ON]->(t)
"""

_MERGE_IMPORTS = """
UNWIND $rows AS row
MERGE (a:Module {name: row.importer})
MERGE (b:Module {name: row.imported})
MERGE (a)-[:IMPORTS]->(b)
"""


def _batched(rows: list[dict[str, Any]]) -> Iterator[list[dict[str, Any]]]:
    for i in range(0, len(rows), BATCH_SIZE):
        yield rows[i : i + BATCH_SIZE]


def ingest_result(client: Neo4jClient, result: ExtractionResult) -> dict[str, int]:
    """Apply schema then load all nodes and edges. Returns per-stage counts."""
    apply_schema(client)

    decl_rows = [d.model_dump(mode="json") for d in result.declarations]
    module_rows = [m.model_dump(mode="json") for m in result.modules]
    in_module_rows = [
        {"name": d.name, "module": d.module} for d in result.declarations if d.module
    ]
    depends_rows = [e.model_dump(mode="json") for e in result.dependencies]
    import_rows = [i.model_dump(mode="json") for i in result.imports]

    counts = {
        "declarations": client.write_batches(_MERGE_DECLARATIONS, _batched(decl_rows)),
        "modules": client.write_batches(_MERGE_MODULES, _batched(module_rows)),
        "in_module": client.write_batches(_MERGE_IN_MODULE, _batched(in_module_rows)),
        "depends_on": client.write_batches(_MERGE_DEPENDS_ON, _batched(depends_rows)),
        "imports": client.write_batches(_MERGE_IMPORTS, _batched(import_rows)),
    }
    return counts
