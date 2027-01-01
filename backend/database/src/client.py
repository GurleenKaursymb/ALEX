
"""
PostgreSQL Client for Neon
Provides a compatible interface for ALEX database operations.
"""

import logging
import os
import re
import uuid

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

logger = logging.getLogger(__name__)


class PostgresClient:
    """PostgreSQL client for Neon using psycopg 3."""

    def __init__(self, database: str = None):
        # Legacy arguments are retained temporarily for compatibility.
        self.database = database or os.environ.get("DATABASE_NAME", "neondb")

        self.database_url = os.environ.get("DATABASE_URL")

        if not self.database_url:
            raise ValueError(
                "Missing DATABASE_URL. "
                "Set DATABASE_URL to your Neon PostgreSQL connection string."
            )

        # Require encrypted connections to the hosted database.
        self.connection = psycopg.connect(
            self.database_url,
            sslmode="require",
            row_factory=dict_row,
            autocommit=True,
            connect_timeout=10,
        )

        self._transaction_id = None

        logger.info("Connected to PostgreSQL database.")

    def _convert_parameters(self, parameters=None) -> Dict[str, Any]:
        """Convert both normal dictionaries and legacy Data API parameters."""

        if not parameters:
            return {}

        if isinstance(parameters, dict):
            values = parameters
        else:
            values = {}

            for parameter in parameters:
                name = parameter["name"]
                value = parameter.get("value", {})

                if value.get("isNull"):
                    converted = None
                elif "stringValue" in value:
                    converted = value["stringValue"]
                elif "longValue" in value:
                    converted = value["longValue"]
                elif "doubleValue" in value:
                    converted = value["doubleValue"]
                elif "booleanValue" in value:
                    converted = value["booleanValue"]
                else:
                    converted = None

                values[name] = converted

        # Adapt Python dictionaries/lists for PostgreSQL JSONB columns.
        return {
            key: Jsonb(value) if isinstance(value, (dict, list)) else value
            for key, value in values.items()
        }

    def _convert_sql(self, sql: str) -> str:
        """Convert Aurora-style :name placeholders to psycopg %(name)s."""

        return re.sub(
            r"(?<!:):([A-Za-z_][A-Za-z0-9_]*)",
            r"%(\1)s",
            sql,
        )

    def _run(self, sql: str, parameters=None):
        """Execute SQL and return rows and affected-row count."""

        converted_sql = self._convert_sql(sql)
        converted_parameters = self._convert_parameters(parameters)

        try:
            with self.connection.cursor() as cursor:
                cursor.execute(converted_sql, converted_parameters)

                rows = (
                    cursor.fetchall()
                    if cursor.description is not None
                    else []
                )

                return rows, cursor.rowcount

        except psycopg.Error:
            logger.exception("PostgreSQL query failed.")
            raise

    def execute(self, sql: str, parameters=None) -> List[Dict]:
        """Execute SQL and return any rows produced by the statement."""

        rows, _ = self._run(sql, parameters)
        return rows

    def query(self, sql: str, parameters=None) -> List[Dict]:
        """Execute a SELECT query and return dictionaries."""

        return self.execute(sql, parameters)

    def query_one(self, sql: str, parameters=None) -> Optional[Dict]:
        """Return the first query result, or None."""

        results = self.query(sql, parameters)
        return results[0] if results else None

    def insert(
        self,
        table: str,
        data: Dict,
        returning: str = None,
    ) -> Optional[str]:
        """Insert a record and optionally return a column value."""

        if not data:
            raise ValueError("Cannot insert an empty record.")

        columns = list(data.keys())
        placeholders = []

        for column, value in data.items():
            placeholder = f":{column}"

            if isinstance(value, (dict, list)):
                placeholder += "::jsonb"
            elif isinstance(value, Decimal):
                placeholder += "::numeric"
            elif isinstance(value, datetime):
                placeholder += "::timestamp"
            elif isinstance(value, date):
                placeholder += "::date"

            placeholders.append(placeholder)

        sql = (
            f"INSERT INTO {table} ({', '.join(columns)}) "
            f"VALUES ({', '.join(placeholders)})"
        )

        if returning:
            sql += f" RETURNING {returning}"

        rows, _ = self._run(sql, data)

        if returning and rows:
            return rows[0].get(returning)

        return None

    def update(
        self,
        table: str,
        data: Dict,
        where: str,
        where_params: Dict = None,
    ) -> int:
        """Update records and return the number of affected rows."""

        if not data:
            return 0

        set_parts = []

        for column, value in data.items():
            placeholder = f":{column}"

            if isinstance(value, (dict, list)):
                placeholder += "::jsonb"
            elif isinstance(value, Decimal):
                placeholder += "::numeric"
            elif isinstance(value, datetime):
                placeholder += "::timestamp"
            elif isinstance(value, date):
                placeholder += "::date"

            set_parts.append(f"{column} = {placeholder}")

        sql = (
            f"UPDATE {table} "
            f"SET {', '.join(set_parts)} "
            f"WHERE {where}"
        )

        parameters = {**data, **(where_params or {})}
        _, row_count = self._run(sql, parameters)

        return max(row_count, 0)

    def delete(
        self,
        table: str,
        where: str,
        where_params: Dict = None,
    ) -> int:
        """Delete records and return the number of affected rows."""

        sql = f"DELETE FROM {table} WHERE {where}"
        _, row_count = self._run(sql, where_params)

        return max(row_count, 0)

    def begin_transaction(self) -> str:
        """Begin an explicit transaction."""

        if self._transaction_id is not None:
            raise RuntimeError("A transaction is already active.")

        self.connection.execute("BEGIN")
        self._transaction_id = str(uuid.uuid4())

        return self._transaction_id

    def commit_transaction(self, transaction_id: str):
        """Commit the active transaction."""

        self._check_transaction(transaction_id)

        try:
            self.connection.execute("COMMIT")
        finally:
            self._transaction_id = None

    def rollback_transaction(self, transaction_id: str):
        """Roll back the active transaction."""

        self._check_transaction(transaction_id)

        try:
            self.connection.execute("ROLLBACK")
        finally:
            self._transaction_id = None

    def _check_transaction(self, transaction_id: str):
        if (
            self._transaction_id is None
            or transaction_id != self._transaction_id
        ):
            raise ValueError("Invalid or inactive transaction ID.")

    def close(self):
        """Close the PostgreSQL connection."""

        if self.connection and not self.connection.closed:
            self.connection.close()
            logger.info("PostgreSQL connection closed.")


# Temporary compatibility alias for existing ALEX imports.
DataAPIClient = PostgresClient
