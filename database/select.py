from database.DBcm import DBContextManager
from flask import current_app


def select_list(_sql: str, param_list: list | tuple) -> tuple:
    """Возвращает кортеж кортежей"""
    with DBContextManager(current_app.config['db_config']) as cursor:
        if cursor is None:
            raise ValueError('Не удалось подключиться')
        else:
            cursor.execute(_sql, param_list)
            result = cursor.fetchall()
            return result


def select_dict(sql: str, params: tuple) -> dict:
    """Выполняет SQL запрос и возвращает результат в виде словаря"""
    try:
        with DBContextManager(current_app.config['db_config']) as cursor:
            if cursor is None:
                return {}

            cursor.execute(sql, params)
            result = cursor.fetchone()

            if result is None:
                return {}

            # В DBcm используется DictCursor, поэтому результат уже словарь
            return result if isinstance(result, dict) else {}

    except Exception as e:
        current_app.logger.error(f"Ошибка выполнения запроса: {e}")
        return {}


def execute_sql(_sql: str, param_list: list) -> bool:
    """Выполнение INSERT, UPDATE, DELETE"""
    with DBContextManager(current_app.config['db_config']) as cursor:
        if cursor is None:
            raise ValueError('Не удалось подключиться')
        else:
            cursor.execute(_sql, param_list)
            return True


def execute_dict(_sql: str, user_input: dict) -> bool:
    """Выполнение SQL с параметрами из словаря"""
    user_list = []
    for key in user_input:
        user_list.append(user_input[key])
    return execute_sql(_sql, user_list)


# Функции для работы с процедурами через прямой SQL
def call_procedure(proc_name: str, params: list = None) -> list:
    """Вызов процедуры через прямой SQL"""
    if params is None:
        params = []

    with DBContextManager(current_app.config['db_config']) as cursor:
        if cursor is None:
            return []

        placeholders = ', '.join(['%s'] * len(params))
        sql = f"CALL {proc_name}({placeholders})"

        cursor.execute(sql, params)

        # Получаем все результаты
        results = []
        if cursor.description:
            rows = cursor.fetchall()
            for row in rows:
                results.append(row)

        # Обрабатываем множественные результаты
        try:
            while cursor.nextset():
                if cursor.description:
                    rows = cursor.fetchall()
                    for row in rows:
                        results.append(row)
        except:
            pass

        return results


def call_procedure_dict(proc_name: str, params: dict) -> dict:
    """Вызов процедуры с параметрами из словаря"""
    param_list = list(params.values())
    results = call_procedure(proc_name, param_list)
    return results[0] if results else {}