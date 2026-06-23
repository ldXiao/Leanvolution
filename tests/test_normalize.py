"""Unit tests for the extraction normalizer (raw JSON -> records)."""

from __future__ import annotations

from leanvolution.extraction.normalize import build_result, infer_kind
from leanvolution.models import DeclKind
from tests.fixtures import RAW_DECLARATIONS


def test_infer_kind_from_keyword():
    assert infer_kind({"kind": "theorem"}) is DeclKind.theorem
    assert infer_kind({"kind": "def"}) is DeclKind.definition
    assert infer_kind({}) is DeclKind.other


def test_build_result_declarations_and_props():
    result = build_result(RAW_DECLARATIONS)
    by_name = {d.name: d for d in result.declarations}

    assert set(by_name) == {
        "Nat.add_zero",
        "Nat.add_succ",
        "Nat.add_comm",
        "Nat.double",
    }
    # theorems are propositions; defs are not.
    assert by_name["Nat.add_comm"].is_prop is True
    assert by_name["Nat.double"].is_prop is False


def test_dependencies_drop_dangling_and_dedup():
    result = build_result(RAW_DECLARATIONS)
    edges = {(e.source, e.target) for e in result.dependencies}

    # Known premises become edges...
    assert ("Nat.add_succ", "Nat.add_zero") in edges
    assert ("Nat.add_comm", "Nat.add_succ") in edges
    # ...dangling premise pointing outside the trace is dropped.
    assert all(t != "Missing.External.lemma" for _, t in edges)
    # Duplicate premise collapses to a single edge.
    assert len([e for e in result.dependencies if e == _edge("Nat.add_comm", "Nat.add_zero")]) == 1


def test_module_and_imports():
    result = build_result(RAW_DECLARATIONS)
    module_names = {m.name for m in result.modules}
    assert "Mathlib.Data.Nat.Basic" in module_names
    assert "Mathlib.Logic.Basic" in module_names  # pulled in via module_imports

    imports = {(i.importer, i.imported) for i in result.imports}
    assert ("Mathlib.Data.Nat.Basic", "Mathlib.Logic.Basic") in imports


def test_embedding_text_includes_doc():
    result = build_result(RAW_DECLARATIONS)
    add_zero = next(d for d in result.declarations if d.name == "Nat.add_zero")
    text = add_zero.embedding_text()
    assert "Nat.add_zero" in text
    assert "Adding zero on the right." in text


def _edge(source: str, target: str):
    from leanvolution.models import DependencyEdge

    return DependencyEdge(source=source, target=target)
