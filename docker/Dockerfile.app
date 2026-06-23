# Python application image: extraction driver, graph ingest, embeddings, API.
FROM python:3.12-slim

# uv for fast, reproducible installs.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    UV_SYSTEM_PYTHON=1

WORKDIR /app

# Install dependencies first for layer caching.
COPY pyproject.toml README.md ./
COPY src ./src
RUN uv pip install --system -e ".[dev]"

# Source is bind-mounted in compose for dev; copied here for standalone runs.
COPY . .

EXPOSE 8000
CMD ["leanvolution", "serve", "--host", "0.0.0.0", "--port", "8000"]
