from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)

try:
    import pymysql
    from pymysql.cursors import DictCursor
except Exception:
    pymysql = None


class DBContextManager:
    def __init__(self, db_config: Dict[str, Any]):
        self._db_config = db_config
        self._conn: Optional["pymysql.connections.Connection"] = None
        self._cursor: Optional["pymysql.cursors.Cursor"] = None


    def __enter__(self):
        if pymysql is None:
            return None
        try:
            self._conn = pymysql.connect(
                host=self._db_config.get('host'),
                user=self._db_config.get('user'),
                password=self._db_config.get('password'),
                database=self._db_config.get('database'),
                cursorclass=DictCursor,
                charset='utf8mb4',
                autocommit=True,
            )
            self._cursor = self._conn.cursor()
            return self._cursor
        except Exception as e:
            logger.error(f"Database connection error: {e}")
            self._cursor = None
            return None

    def __exit__(self, exc_type, exc_val, exc_tb):
        try:
            if self._cursor is not None:
                self._cursor.close()
        finally:
            if self._conn is not None:
                self._conn.close()
        return False


class ProcedureDBContextManager(DBContextManager):
    """Специальный контекстный менеджер для работы с хранимыми процедурами"""

    def __enter__(self):
        if pymysql is None:
            return None
        try:
            self._conn = pymysql.connect(
                host=self._db_config.get('host'),
                user=self._db_config.get('user'),
                password=self._db_config.get('password'),
                database=self._db_config.get('database'),
                cursorclass=DictCursor,
                charset='utf8mb4',
                autocommit=True,
            )
            # Для процедур используем курсор без DictCursor
            self._cursor = self._conn.cursor()
            return self._cursor
        except Exception as e:
            logger.error(f"Database connection error for procedures: {e}")
            self._cursor = None
            return None