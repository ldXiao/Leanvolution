"""Normalize raw traced declarations into stable `ExtractionResult` records.

The rest of the system depends only on `leanvolution.models`. This module is the
single place that knows how to turn loosely-typed "raw" declaration dicts (as
produced by `trace.py` from LeanDojo-v2 output, or loaded from a precomputed
benchmark dataset) into typed records.

A *raw declaration* dict is expected to look like::

    {
        "name": "Nat.add_comm",
        "kind": "theorem",            # optional; inferred if absent
        "type": "∀ (n m : ℕ), n + m = m + n",
        "doc": "Addition is commutative.",  # optional
        "module": "Mathlib.Data.Nat.Basic",
        "file": "Mathlib/Data/Nat/Basic.lean",  # optional
        "line": 42,                    # optional
        "is_prop": true,               # optional; inferred if absent
        "premises": ["Nat.succ_add", "Nat.add_zero"]  # dependency targets
    }

This shape is intentionally permissive so it can absorb minor LeanDojo-v2 schema
changes without touching the graph layer.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path

import orjson

from leanvolution.models import (
    DeclarationRecord,
    DeclKind,
    DependencyEdge,
    ExtractionResult,
    ModuleImport,
    ModuleRecord,
)

# Lean keywords that introduce a declaration, mapped to our kinds. Used when the
# raw record carries no explicit "kind".
_KIND_KEYWORDS: dict[str, DeclKind] = {
    "theorem": DeclKind.theorem,
    "lemma": DeclKind.lemma,
    "def": DeclKind.definition,
    "abbrev": DeclKind.abbrev,
    "axiom": DeclKind.axiom,
    "structure": DeclKind.structure,
    "inductive": DeclKind.inductive,
    "instance": DeclKind.instance,
}


def infer_kind(raw: dict) -> DeclKind:
    """Best-effort declaration kind from explicit field, else from the type."""
    explicit = (raw.get("kind") or "").strip().lower()
    if explicit in _KIND_KEYWORDS:
        return _KIND_KEYWORDS[explicit]
    if explicit == "lemma":  # treat as theorem-like; kept distinct above
        return DeclKind.lemma
    return DeclKind.other


def _infer_is_prop(raw: dict, kind: DeclKind) -> bool:
    """Whether the declaration is a proposition.

    Prefer an explicit flag; otherwise theorems/lemmas/axioms are propositions.
    LeanDojo-v2 can supply this precisely (the elaborated type is a `Prop`); the
    keyword heuristic is the fallback.
    """
    if "is_prop" in raw:
        return bool(raw["is_prop"])
    return kind in (DeclKind.theorem, DeclKind.lemma, DeclKind.axiom)


def normalize_declaration(raw: dict) -> DeclarationRecord:
    """Map one raw declaration dict to a `DeclarationRecord`."""
    kind = infer_kind(raw)
    return DeclarationRecord(
        name=raw["name"],
        kind=kind,
        signature=(raw.get("type") or raw.get("signature") or "").strip(),
        docstring=(raw.get("doc") or raw.get("docstring")) or None,
        module=raw.get("module") or "",
        file=raw.get("file") or raw.get("file_path"),
        line=raw.get("line"),
        is_prop=_infer_is_prop(raw, kind),
    )


def build_result(raw_declarations: Iterable[dict]) -> ExtractionResult:
    """Assemble a full `ExtractionResult` from raw declaration dicts.

    Derives declaration nodes, dependency edges (from each record's ``premises``),
    module nodes, and module import edges (from each record's ``module_imports``).
    Dependency targets pointing at declarations not present in the trace are
    dropped, so the graph never references dangling premises.
    """
    declarations: list[DeclarationRecord] = []
    raw_list = list(raw_declarations)

    for raw in raw_list:
        declarations.append(normalize_declaration(raw))

    known_names = {d.name for d in declarations}

    dependencies: list[DependencyEdge] = []
    modules: set[str] = set()
    imports: set[tuple[str, str]] = set()

    for raw in raw_list:
        name = raw["name"]
        module = raw.get("module") or ""
        if module:
            modules.add(module)
        for premise in raw.get("premises", []) or []:
            target = premise if isinstance(premise, str) else premise.get("name")
            if target and target in known_names and target != name:
                dependencies.append(DependencyEdge(source=name, target=target))
        for imported in raw.get("module_imports", []) or []:
            if module and imported and imported != module:
                modules.add(imported)
                imports.add((module, imported))

    # Deduplicate dependency edges.
    seen: set[tuple[str, str]] = set()
    unique_deps: list[DependencyEdge] = []
    for edge in dependencies:
        key = (edge.source, edge.target)
        if key not in seen:
            seen.add(key)
            unique_deps.append(edge)

    return ExtractionResult(
        declarations=declarations,
        dependencies=unique_deps,
        modules=[ModuleRecord(name=m) for m in sorted(modules)],
        imports=[ModuleImport(importer=a, imported=b) for a, b in sorted(imports)],
    )


def load_raw_jsonl(path: Path) -> list[dict]:
    """Load raw declaration dicts from a JSONL file (one object per line)."""
    records: list[dict] = []
    with path.open("rb") as fh:
        for line in fh:
            line = line.strip()
            if line:
                records.append(orjson.loads(line))
    return records


def save_extraction(result: ExtractionResult, path: Path) -> None:
    """Persist a normalized `ExtractionResult` as JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(orjson.dumps(result.model_dump(mode="json"), option=orjson.OPT_INDENT_2))


def load_extraction(path: Path) -> ExtractionResult:
    """Load a normalized `ExtractionResult` previously written by `save_extraction`."""
    return ExtractionResult.model_validate(json.loads(path.read_text(encoding="utf-8")))
