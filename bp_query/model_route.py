from dataclasses import dataclass
from database.select import select_dict, select_list


@dataclass
class ResultInfo:
    result: list
    status: bool
    err_message: str


def model_route(provider, user_input: dict) -> ResultInfo:
    query_name = user_input.get('query_name')

    try:
        if not query_name:
            return ResultInfo(result=[], status=False, err_message="Не указано имя запроса")

        # Получаем SQL из соответствующего файла
        _sql = provider.get(f'{query_name}.sql')
        if not _sql:
            return ResultInfo(result=[], status=False, err_message="SQL файл не найден")

        # Собираем параметры для запроса
        params = []
        if query_name == 'external_history_by_passport':
            params = [user_input.get('diagnosis')]
        elif query_name == 'internal_history_by_doctor':
            params = [user_input.get('doctor_id')]
        elif query_name == 'consultations_by_history':
            params = [user_input.get('doctor_id')]

        # Определяем, какой запрос использовать: для одного результата или для списка
        # Запросы, которые возвращают множество записей, должны использовать select_list
        queries_for_list = ['external_history_by_passport', 'internal_history_by_doctor', 'consultations_by_history']

        if query_name in queries_for_list:
            # Используем select_list для получения множества записей
            result_tuples = select_list(_sql, params)
            # Преобразуем кортежи в словари
            result = []
            for row in result_tuples:
                if isinstance(row, tuple):
                    # Создаем словарь с числовыми ключами или используем известные имена полей
                    result.append(dict(enumerate(row)))
                else:
                    result.append(row)
        else:
            # Для запросов, возвращающих одну запись, используем select_dict
            result_dict = select_dict(_sql, tuple(params) if params else ())
            result = [result_dict] if result_dict else []

        return ResultInfo(result=result, status=True, err_message='')

    except Exception as e:
        return ResultInfo(result=[], status=False, err_message=str(e))