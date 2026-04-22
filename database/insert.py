from database.DBcm import DBContextManager
from flask import current_app
import logging

logger = logging.getLogger(__name__)


def call_proc(proc_name: str, param_list: list = None) -> dict:
    """Вызов процедуры - возвращает словарь"""
    if param_list is None:
        param_list = []

    with DBContextManager(current_app.config['db_config']) as cursor:
        if cursor is None:
            logger.error("Cannot connect to database")
            return {}

        try:
            # Формируем вызов процедуры
            placeholders = ', '.join(['%s'] * len(param_list))
            sql = f"CALL {proc_name}({placeholders})"

            logger.debug(f"Executing procedure: {sql} with params: {param_list}")
            cursor.execute(sql, param_list)

            # Получаем первый набор результатов
            if cursor.description:
                result = cursor.fetchone()
                return result if result else {}

            # Если нет результатов, проверяем есть ли другие наборы
            try:
                while cursor.nextset():
                    if cursor.description:
                        result = cursor.fetchone()
                        return result if result else {}
            except Exception as e:
                logger.debug(f"No more result sets or error: {e}")

            return {}

        except Exception as e:
            logger.error(f"Error calling procedure {proc_name}: {e}")
            return {}


def call_proc_list(proc_name: str, param_list: list = None) -> list:
    """Вызов процедуры, возвращающей список"""
    if param_list is None:
        param_list = []

    with DBContextManager(current_app.config['db_config']) as cursor:
        if cursor is None:
            logger.error("Cannot connect to database")
            return []

        try:
            # Формируем вызов процедуры
            placeholders = ', '.join(['%s'] * len(param_list))
            sql = f"CALL {proc_name}({placeholders})"

            logger.debug(f"Executing procedure: {sql} with params: {param_list}")
            cursor.execute(sql, param_list)

            results = []

            # Получаем первый набор результатов
            if cursor.description:
                rows = cursor.fetchall()
                for row in rows:
                    results.append(row)

            # Проверяем есть ли другие наборы
            try:
                while cursor.nextset():
                    if cursor.description:
                        rows = cursor.fetchall()
                        for row in rows:
                            results.append(row)
            except Exception as e:
                logger.debug(f"No more result sets or error: {e}")

            return results

        except Exception as e:
            logger.error(f"Error calling procedure {proc_name}: {e}")
            return []


def call_proc_scalar(proc_name: str, param_list: list = None):
    """Вызов процедуры, возвращающей скалярное значение"""
    if param_list is None:
        param_list = []

    with DBContextManager(current_app.config['db_config']) as cursor:
        if cursor is None:
            logger.error("Cannot connect to database")
            return None

        try:
            # Формируем вызов процедуры
            placeholders = ', '.join(['%s'] * len(param_list))
            sql = f"CALL {proc_name}({placeholders})"

            logger.debug(f"Executing procedure: {sql} with params: {param_list}")
            cursor.execute(sql, param_list)

            # Получаем первый результат
            if cursor.description:
                row = cursor.fetchone()
                if row:
                    # Возвращаем первое значение из первой строки
                    values = list(row.values())
                    return values[0] if values else None

            # Проверяем есть ли другие наборы
            try:
                while cursor.nextset():
                    if cursor.description:
                        row = cursor.fetchone()
                        if row:
                            values = list(row.values())
                            return values[0] if values else None
            except Exception as e:
                logger.debug(f"No more result sets or error: {e}")

            return None

        except Exception as e:
            logger.error(f"Error calling procedure {proc_name}: {e}")
            return None


def call_proc_no_result(proc_name: str, param_list: list = None):
    """Вызов процедуры без получения результатов"""
    if param_list is None:
        param_list = []

    with DBContextManager(current_app.config['db_config']) as cursor:
        if cursor is None:
            logger.error("Cannot connect to database")
            return False

        try:
            # Формируем вызов процедуры
            placeholders = ', '.join(['%s'] * len(param_list))
            sql = f"CALL {proc_name}({placeholders})"

            logger.debug(f"Executing procedure: {sql} with params: {param_list}")
            cursor.execute(sql, param_list)

            # Для процедур без возвращаемого значения пропускаем результаты
            try:
                while cursor.nextset():
                    pass
            except:
                pass

            return True

        except Exception as e:
            logger.error(f"Error calling procedure {proc_name}: {e}")
            return False


def call_proc_dict(proc_name: str, params: dict) -> dict:
    """Вызов процедуры с параметрами из словаря"""
    if params is None:
        return call_proc(proc_name)

    # Преобразуем словарь в список значений
    param_list = list(params.values())
    return call_proc(proc_name, param_list)