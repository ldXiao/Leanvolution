"""Drive LeanDojo-v2 to trace the `lean/` project and normalize its output.

LeanDojo-v2 (https://github.com/lean-dojo/LeanDojo-v2) is the maintained
successor to the deprecated original `lean-dojo`. It traces a Lake project and
emits structured artifacts (JSONL + ``*.ast.json``) with fully-elaborated
declaration types and premise/dependency edges.

Because LeanDojo-v2 is young and its on-disk schema may shift between releases,
this module keeps the v2-specific code in ONE place — `_raw_from_leandojo` — and
converts whatever it produces into the permissive "raw declaration" dicts that
`normalize.build_result` understands. If you upgrade LeanDojo-v2 and the field
names change, adjust only `_raw_from_leandojo`.
"""

from __future__ import annotations

from pathlib import Path

from leanvolution.extraction.normalize import (
    build_result,
    load_raw_jsonl,
    save_extraction,
)
from leanvolution.models import ExtractionResult


def trace_project(
    lean_dir: Path,
    output_path: Path,
    *,
    mode: str = "subset",
) -> ExtractionResult:
    """Trace the Lake project at `lean_dir` and write a normalized result.

    `mode` is informational here — the actual scope is controlled by
    `lean/Leanvolution/Imports.lean` (subset modules vs. `import Mathlib`).

    Returns the normalized `ExtractionResult` and also persists it to
    `output_path` for the ingest step to consume.
    """
    raw_declarations = _raw_from_leandojo(lean_dir, mode=mode)
    result = build_result(raw_declarations)
    save_extraction(result, output_path)
    return result


def trace_from_benchmark(benchmark_dir: Path, output_path: Path) -> ExtractionResult:
    """Fast path: build the graph from a precomputed LeanDojo Benchmark dataset.

    Expects a directory containing a ``declarations.jsonl`` of raw declaration
    dicts (see `normalize` for the shape). This skips the heavy local trace and
    lets you populate the graph directly from published extractions.
    """
    jsonl = benchmark_dir / "declarations.jsonl"
    if not jsonl.exists():
        raise FileNotFoundError(
            f"Expected {jsonl} (a JSONL of raw declaration dicts). "
            "Point --benchmark-dir at an unpacked LeanDojo Benchmark export."
        )
    result = build_result(load_raw_jsonl(jsonl))
    save_extraction(result, output_path)
    return result


def _raw_from_leandojo(lean_dir: Path, *, mode: str) -> list[dict]:
    """Run LeanDojo-v2 over `lean_dir` and yield raw declaration dicts.

    THIS is the integration seam with LeanDojo-v2. It is written against the
    documented tracing flow; verify field names against your installed v2
    release and adjust the mapping below if needed.
    """
    try:
        import lean_dojo  # noqa: F401
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise RuntimeError(
            "lean-dojo (LeanDojo-v2) is not installed. Install project deps "
            "(`uv pip install -e .`) and ensure an elan Lean toolchain is "
            "available, then re-run `leanvolution trace`."
        ) from exc

    from lean_dojo import LeanGitRepo, trace  # type: ignore

    # Trace the local Lake project. LeanDojo resolves the toolchain from
    # `lean/lean-toolchain` and mathlib from `lean/lakefile.toml`.
    repo = LeanGitRepo.from_path(lean_dir)  # type: ignore[attr-defined]
    traced_repo = trace(repo)

    raw: list[dict] = []
    for thm in traced_repo.get_traced_theorems():  # type: ignore[attr-defined]
        # Map a LeanDojo traced theorem -> raw declaration dict. Adjust attribute
        # access here to match your LeanDojo-v2 version.
        premises = [
            p.full_name
            for tac in getattr(thm, "traced_tactics", []) or []
            for p in getattr(tac, "premises", []) or []
            if getattr(p, "full_name", None)
        ]
        raw.append(
            {
                "name": thm.full_name,
                "kind": getattr(thm, "kind", None),
                "type": getattr(thm, "type", "") or getattr(thm, "statement", ""),
                "doc": getattr(thm, "doc", None),
                "module": _module_of(getattr(thm, "file_path", None)),
                "file": str(getattr(thm, "file_path", "") or "") or None,
                "line": getattr(getattr(thm, "start", None), "line_nb", None),
                "is_prop": True,  # traced theorems are propositions
                "premises": premises,
            }
        )
    return raw


def _module_of(file_path: object) -> str:
    """Derive a dotted Lean module name from a traced file path."""
    if not file_path:
        return ""
    p = Path(str(file_path))
    parts = list(p.with_suffix("").parts)
    return ".".join(parts)
