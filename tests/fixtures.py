"""Shared test fixtures: a small set of raw traced declarations."""

from __future__ import annotations

# Mimics the permissive "raw declaration" shape produced by the LeanDojo-v2
# adapter in leanvolution.extraction.trace.
RAW_DECLARATIONS: list[dict] = [
    {
        "name": "Nat.add_zero",
        "kind": "theorem",
        "type": "∀ (n : ℕ), n + 0 = n",
        "doc": "Adding zero on the right.",
        "module": "Mathlib.Data.Nat.Basic",
        "file": "Mathlib/Data/Nat/Basic.lean",
        "line": 10,
        "premises": [],
    },
    {
        "name": "Nat.add_succ",
        "kind": "theorem",
        "type": "∀ (n m : ℕ), n + Nat.succ m = Nat.succ (n + m)",
        "module": "Mathlib.Data.Nat.Basic",
        "premises": ["Nat.add_zero", "Missing.External.lemma"],
    },
    {
        "name": "Nat.add_comm",
        "kind": "theorem",
        "type": "∀ (n m : ℕ), n + m = m + n",
        "module": "Mathlib.Data.Nat.Basic",
        # Duplicate premise to exercise de-duplication.
        "premises": ["Nat.add_zero", "Nat.add_succ", "Nat.add_zero"],
        "module_imports": ["Mathlib.Logic.Basic"],
    },
    {
        "name": "Nat.double",
        "kind": "def",
        "type": "ℕ → ℕ",
        "module": "Mathlib.Data.Nat.Basic",
        "premises": [],
    },
]
