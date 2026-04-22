import os
import re


class SQLProvider:
    def __init__(self, file_path):  # file_path: директория, в которой лежат все файлы
        self.scripts = {}  # инициализируем словарь
        for file in os.listdir(file_path):  # Цикл по всем файлам во входной директории
            file_full_path = f'{file_path}/{file}'

            # Пробуем разные кодировки по очереди
            encodings_to_try = ['utf-8', 'cp1251', 'windows-1251']

            for encoding in encodings_to_try:
                try:
                    with open(file_full_path, 'r', encoding=encoding) as f:
                        _sql = f.read()
                    break  # Если удалось прочитать, выходим из цикла
                except UnicodeDecodeError:
                    continue  # Пробуем следующую кодировку
            else:
                # Если ни одна кодировка не подошла
                raise UnicodeDecodeError(f"Не удалось декодировать файл {file} с помощью кодировок: {encodings_to_try}")

            self.scripts[file] = _sql

    def get(self, file, params=None):
        """
        Получение SQL запроса с подстановкой параметров

        Args:
            file: имя SQL файла
            params: словарь с параметрами для подстановки (опционально)

        Returns:
            SQL запрос с подставленными параметрами или кортеж (sql, param_list)
        """
        _sql = self.scripts[file]

        if params is None:
            return _sql

        # Поддержка именованных параметров в формате :param_name
        # Заменяем на %s и создаем список параметров в правильном порядке
        param_list = []
        param_pattern = r':(\w+)'

        def replace_param(match):
            param_name = match.group(1)
            if param_name in params:
                param_list.append(params[param_name])
                return '%s'
            else:
                raise ValueError(f"Параметр {param_name} не найден в переданных параметрах")

        sql_with_params = re.sub(param_pattern, replace_param, _sql)

        return sql_with_params, tuple(param_list)