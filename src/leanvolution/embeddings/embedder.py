"""Pluggable embedder interface and a sentence-transformers default.

The `Embedder` protocol lets the future NL↔Lean translation work swap in a
different model (or a remote API) without touching ingest/query code.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from leanvolution.config import Settings, get_settings


@runtime_checkable
class Embedder(Protocol):
    """Anything that turns texts into fixed-length vectors."""

    @property
    def dim(self) -> int: ...

    def encode(self, texts: list[str]) -> list[list[float]]: ...


class SentenceTransformerEmbedder:
    """Default embedder backed by a local sentence-transformers model."""

    def __init__(self, model_name: str, expected_dim: int | None = None) -> None:
        # Imported lazily so the package import stays cheap (and importable in
        # environments without torch, e.g. for unit tests that inject a fake).
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)
        self._dim = self._model.get_sentence_embedding_dimension()
        if expected_dim is not None and expected_dim != self._dim:
            raise ValueError(
                f"EMBEDDING_DIM={expected_dim} does not match model '{model_name}' "
                f"dimension {self._dim}. Update EMBEDDING_DIM and the vector index."
            )

    @property
    def dim(self) -> int:
        return self._dim

    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = self._model.encode(
            texts, normalize_embeddings=True, convert_to_numpy=True
        )
        return [v.tolist() for v in vectors]


def get_embedder(settings: Settings | None = None) -> Embedder:
    settings = settings or get_settings()
    return SentenceTransformerEmbedder(
        settings.embedding_model, expected_dim=settings.embedding_dim
    )
