# Leanvolution

A knowledge graph of **mathlib4**'s theorems, propositions, and definitions and their
dependencies — the foundation for future bidirectional **natural-language ↔ Lean4 proof**
translation.

## Approach

We do **not** parse Lean source with Python (Lean's syntax is user-extensible via
macros/notation, so external parsers can't resolve real dependencies). Instead we extract
structured data *from Lean itself* using [**LeanDojo-v2**](https://github.com/lean-dojo/LeanDojo-v2),
which traces a Lake project and emits JSONL + `*.ast.json` with fully-elaborated theorem
types and premise/dependency edges. Python orchestrates, builds the graph, and does ML.

## Stack

| Layer | Choice |
|---|---|
| Lean extraction | LeanDojo-v2 tracing an explicit mathlib dependency |
| Database | Neo4j 5 (property graph **and** native vector index) |
| App | Python 3.12 — typer CLI, FastAPI, sentence-transformers embeddings |
| Orchestration | Docker Compose |

## Quickstart

```bash
cp .env.example .env
docker compose up -d neo4j        # Neo4j browser at http://localhost:7474

# Build the app image and run the pipeline:
docker compose build app
docker compose run --rm app leanvolution trace --mode subset
docker compose run --rm app leanvolution ingest
docker compose run --rm app leanvolution embed
docker compose up -d app          # FastAPI at http://localhost:8000/docs
```

### Pipeline stages (`leanvolution <cmd>`)

- `trace`  — drive LeanDojo-v2 over `lean/`, writing artifacts to `DATA_DIR`.
- `ingest` — normalize artifacts and load nodes/edges into Neo4j (idempotent).
- `embed`  — compute statement embeddings and populate the vector index.
- `serve`  — run the FastAPI query API.

## Graph schema

- `(:Declaration {name, kind, signature, docstring, module, file, line, isProp, embedding})`
- `(:Module {name})`
- `(:Declaration)-[:DEPENDS_ON]->(:Declaration)`
- `(:Declaration)-[:IN_MODULE]->(:Module)`
- `(:Module)-[:IMPORTS]->(:Module)`

## Notes

- Tracing **full** mathlib is heavy (hours, tens of GB). The default `subset` mode traces a
  handful of modules listed in `lean/Leanvolution/Imports.lean`. Use `--mode full` once you
  want everything (`import Mathlib`).
- `ingest` also accepts a precomputed LeanDojo Benchmark dataset as a fast path (no local
  trace required).
- Keep `lean/lean-toolchain` and the mathlib revision in `lean/lakefile.toml` aligned with the
  Lean version LeanDojo-v2 supports.
