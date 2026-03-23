import logging
from datetime import date, datetime
from typing import Any, Dict

logger = logging.getLogger(__name__)

MAX_ROWS = 100


class SQLExecutor:
    def __init__(self, db_type: str, connection_params: Dict[str, Any]):
        self.db_type = db_type
        self.connection_params = connection_params

    def _get_connection(self):
        if self.db_type == "sqlite":
            import sqlite3
            return sqlite3.connect(self.connection_params["path"])
        if self.db_type == "postgresql":
            import psycopg2
            params = {k: v for k, v in self.connection_params.items() if k != "db_type"}
            return psycopg2.connect(**params)
        raise ValueError(f"Unsupported db_type: {self.db_type}")

    def _validate_sql(self, sql: str) -> None:
        first_token = sql.strip().split()[0].upper()
        if first_token not in {"SELECT", "WITH", "EXPLAIN"}:
            raise ValueError(f"Only SELECT/WITH/EXPLAIN queries are permitted, got: {first_token}")

    def execute(self, sql: str) -> Dict[str, Any]:
        try:
            self._validate_sql(sql)
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(sql)
            rows = cursor.fetchmany(MAX_ROWS)
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            conn.close()
            def _serialize(v: Any) -> Any:
                if isinstance(v, (datetime, date)):
                    return v.isoformat()
                return v

            return {
                "rows": [[_serialize(c) for c in r] for r in rows],
                "columns": columns,
                "row_count": len(rows),
            }
        except Exception as exc:
            logger.warning("SQL execution failed: %s", exc)
            return {"error": str(exc)}
