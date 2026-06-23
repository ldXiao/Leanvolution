"""Normalized records produced by extraction and consumed by graph ingest.

These are deliberately decoupled from LeanDojo-v2's on-disk schema: the
normalizer in `leanvolution.extraction` maps traced JSON into these models, so
the rest of the system depends only on this stable shape.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class DeclKind(str, Enum):
    theorem = "theorem"
    lemma = "lemma"
    definition = "def"
    axiom = "axiom"
    structure = "structure"
    inductive = "inductive"
    instance = "instance"
    abbrev = "abbrev"
    other = "other"


class DeclarationRecord(BaseModel):
    """A single Lean declaration (theorem / def / axiom / ...)."""

    name: str = Field(..., description="Fully-qualified Lean name, e.g. 'Nat.add_comm'.")
    kind: DeclKind = DeclKind.other
    signature: str = Field("", description="Pretty-printed type/statement.")
    docstring: str | None = None
    module: str = Field("", description="Module the declaration lives in, e.g. 'Mathlib.Data.Nat.Basic'.")
    file: str | None = None
    line: int | None = None
    is_prop: bool = Field(
        False,
        description="True if the declaration's type is a Prop (theorem/lemma/proposition).",
    )

    def embedding_text(self) -> str:
        """Text fed to the embedder: statement plus docstring when present."""
        parts = [f"{self.name} : {self.signature}".strip()]
        if self.docstring:
            parts.append(self.docstring.strip())
        return "\n".join(p for p in parts if p)


class DependencyEdge(BaseModel):
    """`source` declaration uses `target` declaration as a premise/dependency."""

    source: str
    target: str


class ModuleRecord(BaseModel):
    name: str


class ModuleImport(BaseModel):
    """`importer` module imports `imported` module."""

    importer: str
    imported: str


class ExtractionResult(BaseModel):
    """Everything the ingest step needs, in one serializable bundle."""

    declarations: list[DeclarationRecord] = Field(default_factory=list)
    dependencies: list[DependencyEdge] = Field(default_factory=list)
    modules: list[ModuleRecord] = Field(default_factory=list)
    imports: list[ModuleImport] = Field(default_factory=list)
