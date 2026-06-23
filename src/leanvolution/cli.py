"""`leanvolution` command-line interface: trace | ingest | embed | serve."""

from __future__ import annotations

from pathlib import Path

import typer

from leanvolution.config import get_settings

app = typer.Typer(
    add_completion=False,
    help="Build and query a mathlib4 knowledge graph (LeanDojo-v2 + Neo4j).",
)


def _extraction_path() -> Path:
    return get_settings().data_dir / "extraction.json"


@app.command()
def trace(
    mode: str = typer.Option(
        None, help="'subset' (default, dev) or 'full' (import Mathlib)."
    ),
    benchmark_dir: Path | None = typer.Option(
        None,
        help="Fast path: build from a precomputed LeanDojo Benchmark export "
        "(directory with declarations.jsonl) instead of tracing locally.",
    ),
) -> None:
    """Trace the lean/ project with LeanDojo-v2 and write normalized records."""
    from leanvolution.extraction.trace import trace_from_benchmark, trace_project

    settings = get_settings()
    mode = mode or settings.extraction_mode
    out = _extraction_path()

    if benchmark_dir is not None:
        result = trace_from_benchmark(benchmark_dir, out)
        typer.echo(f"Loaded benchmark from {benchmark_dir}.")
    else:
        typer.echo(f"Tracing {settings.lean_project_dir} (mode={mode}) — this can take a while...")
        result = trace_project(settings.lean_project_dir, out, mode=mode)

    typer.echo(
        f"Extracted {len(result.declarations)} declarations, "
        f"{len(result.dependencies)} dependency edges, "
        f"{len(result.modules)} modules. Wrote {out}."
    )


@app.command()
def ingest(
    extraction: Path | None = typer.Option(
        None, help="Path to extraction.json (defaults to DATA_DIR/extraction.json)."
    ),
) -> None:
    """Load normalized records into Neo4j (idempotent)."""
    from leanvolution.extraction.normalize import load_extraction
    from leanvolution.graph import get_client, ingest_result

    path = extraction or _extraction_path()
    if not path.exists():
        raise typer.BadParameter(f"{path} not found — run `leanvolution trace` first.")

    result = load_extraction(path)
    with get_client() as client:
        counts = ingest_result(client, result)
    typer.echo(f"Ingested: {counts}")


@app.command()
def embed(
    reembed: bool = typer.Option(False, help="Recompute embeddings for all declarations."),
    batch_size: int = typer.Option(256, help="Encoding batch size."),
) -> None:
    """Compute statement embeddings and populate the vector index."""
    from leanvolution.embeddings import embed_declarations, get_embedder
    from leanvolution.graph import get_client

    embedder = get_embedder()
    with get_client() as client:
        n = embed_declarations(client, embedder, batch_size=batch_size, reembed=reembed)
    typer.echo(f"Embedded {n} declarations.")


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1"),
    port: int = typer.Option(8000),
    reload: bool = typer.Option(False, help="Auto-reload (development)."),
) -> None:
    """Run the FastAPI query service."""
    import uvicorn

    uvicorn.run("leanvolution.api.app:app", host=host, port=port, reload=reload)


@app.command()
def stats() -> None:
    """Print graph summary counts."""
    from leanvolution.graph import get_client
    from leanvolution.graph import queries

    with get_client() as client:
        typer.echo(queries.counts(client))


if __name__ == "__main__":
    app()
