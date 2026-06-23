"""Thin wrapper around the Neo4j Python driver."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from neo4j import Driver, GraphDatabase

from leanvolution.config import Settings, get_settings


class Neo4jClient:
    """Manages a Neo4j driver and exposes small query helpers."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._driver: Driver = GraphDatabase.driver(
            self._settings.neo4j_uri,
            auth=(self._settings.neo4j_user, self._settings.neo4j_password),
        )

    @property
    def settings(self) -> Settings:
        return self._settings

    def close(self) -> None:
        self._driver.close()

    def __enter__(self) -> Neo4jClient:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def run(self, cypher: str, **params: Any) -> list[dict[str, Any]]:
        """Run a single statement, returning rows as dicts."""
        with self._driver.session() as session:
            return [record.data() for record in session.run(cypher, **params)]

    def write_batches(self, cypher: str, batches: Iterable[list[dict[str, Any]]]) -> int:
        """Run a write statement once per batch under `$rows`. Returns row count."""
        total = 0
        with self._driver.session() as session:
            for rows in batches:
                if not rows:
                    continue
                session.execute_write(lambda tx, rows=rows: tx.run(cypher, rows=rows).consume())
                total += len(rows)
        return total

    def verify_connectivity(self) -> None:
        self._driver.verify_connectivity()


def get_client(settings: Settings | None = None) -> Neo4jClient:
    return Neo4jClient(settings)
