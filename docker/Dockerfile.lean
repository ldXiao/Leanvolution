# Lean tracing image: elan + lake toolchain to build mathlib and run
# LeanDojo-v2 extraction. Heavy build; used by `leanvolution trace`.
#
# NOTE: LeanDojo-v2 also drives Lean from the Python app image. This dedicated
# image exists for running/ debugging the Lake build of the lean/ project on its
# own (e.g. `lake exe cache get && lake build`) without the Python layer.
FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl git ca-certificates build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install elan (Lean toolchain manager). Toolchain version comes from
# lean/lean-toolchain at build/trace time.
RUN curl -sSfL https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh \
        -o elan-init.sh \
    && sh elan-init.sh -y --default-toolchain none \
    && rm elan-init.sh
ENV PATH="/root/.elan/bin:${PATH}"

WORKDIR /app/lean
# Bring up the toolchain + mathlib cache when the lean project is mounted.
CMD ["bash", "-lc", "elan toolchain install $(cat lean-toolchain) && lake exe cache get && lake build"]
