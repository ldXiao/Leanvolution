# lean/ — extraction target

A minimal Lake project whose only purpose is to pull in mathlib modules so
LeanDojo-v2 can trace them. `Leanvolution/Imports.lean` controls scope.

```bash
# Inside docker/Dockerfile.lean, or with a local elan toolchain:
elan toolchain install $(cat lean-toolchain)
lake update          # resolve mathlib at the pinned revision
lake exe cache get   # fetch prebuilt mathlib .olean files (much faster)
lake build
```

Keep `lean-toolchain` and the mathlib `version` in `lakefile.toml` in sync.
