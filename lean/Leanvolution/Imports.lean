/-
This file defines the set of mathlib modules that LeanDojo-v2 will trace and
that the knowledge graph will be built from. It is the single knob controlling
extraction scope.

Dev / `subset` mode (default): import a small, fast-to-build slice of mathlib so
the full pipeline can be exercised in minutes. Add or remove modules here.

`full` mode: replace the imports below with a single `import Mathlib` to bring
the entire library into scope. This is heavy (hours to build, tens of GB).
-/

-- subset: a handful of foundational modules with rich dependency structure.
import Mathlib.Logic.Basic
import Mathlib.Data.Nat.Basic
import Mathlib.Data.Nat.GCD.Basic
import Mathlib.Algebra.Group.Basic
import Mathlib.Order.Basic

-- full mode: comment out the lines above and uncomment the line below.
-- import Mathlib
