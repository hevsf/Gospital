from dataclasses import dataclass
from database.select import select_dict

@dataclass
class ResultInfo:
    result: tuple
    status: bool
    err_message: str

def access_route(provider, user_input: dict):
    param_list = [user_input.get('login'), user_input.get('password')]

    combined_result = []
    err_message = ''
    sql_files = ['internal_users.sql', 'external_users.sql']

    for sql_file in sql_files:
        _sql = provider.get(sql_file)
        if _sql is None:
            err_message += f"SQL файл '{sql_file}' не найден. "
            continue

        user = select_dict(_sql, tuple(param_list))  # Используем tuple как требует select_dict
        if user:  # Теперь user - это словарь, проверяем не пустой ли
            combined_result.append(user)  # Добавляем словарь в список

    if not combined_result:
        return ResultInfo(result=(), status=False, err_message="Неверный логин или пароль")

    return ResultInfo(result=combined_result, status=True, err_message=err_message)