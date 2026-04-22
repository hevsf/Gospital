# report_service.py
from dataclasses import dataclass
from datetime import datetime, timedelta
import json
from typing import List, Dict, Any, Optional
from flask import session
import os
import logging
import calendar

from database.select import call_procedure, call_procedure_dict, select_dict, select_list


@dataclass
class ResultInfo:
    result: tuple
    status: bool
    err_message: str


class ReportService:
    """Сервис для работы с отчетами через процедуры"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.reports_config = self._load_reports_config()

    # === Базовые методы для работы с процедурами ===

    def call_proc(self, proc_name: str, params: list = None) -> dict:
        """Вызов процедуры, возвращающей одну запись"""
        if params is None:
            params = []

        param_dict = {f'param_{i}': param for i, param in enumerate(params)}
        result = call_procedure_dict(proc_name, param_dict)

        if isinstance(result, list) and result:
            return result[0] if isinstance(result[0], dict) else {}
        elif isinstance(result, dict):
            return result
        else:
            return {}

    def call_proc_list(self, proc_name: str, params: list = None) -> list:
        """Вызов процедуры, возвращающей список записей"""
        if params is None:
            params = []

        result = call_procedure(proc_name, params)
        if result and isinstance(result, list):
            return [dict(r) if isinstance(r, dict) else r for r in result]
        return []

    # === Загрузка конфигурации отчетов ===

    def _load_reports_config(self) -> Dict[str, Any]:
        """Загрузка конфигурации отчетов из JSON файла"""
        try:
            base_dir = os.path.dirname(__file__)
            config_path = os.path.join(base_dir, 'data', 'reports_config.json')

            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.logger.info(f"Загружена конфигурация из {config_path}")
                    return config
            else:
                self.logger.error(f"Файл конфигурации не найден: {config_path}")
                return {}

        except Exception as e:
            self.logger.error(f"Ошибка загрузки конфигурации: {e}")
            return {}

    # === Методы для работы с пользователями ===

    def get_user_id_by_login(self, login: str) -> Optional[int]:
        """Получение ID пользователя по логину из таблицы internal_users"""
        try:
            sql = "SELECT id FROM internal_users WHERE login = %s"
            result = select_dict(sql, [login])
            if result and 'id' in result:
                return result['id']
        except Exception as e:
            self.logger.error(f"Ошибка получения ID пользователя по логину {login}: {e}")
        return None

    def get_current_user_id(self) -> int:
        """Получение ID текущего пользователя из сессии"""
        try:
            # Сначала проверяем, есть ли уже числовой ID в сессии
            user_id = session.get('user_id')
            if isinstance(user_id, int):
                return user_id

            # Если в сессии хранится логин, получаем ID по нему
            user_login = session.get('user_login') or session.get('user_id')
            if user_login and isinstance(user_login, str):
                user_id = self.get_user_id_by_login(user_login)
                if user_id:
                    # Сохраняем ID в сессии для будущих запросов
                    session['user_id'] = user_id
                    return user_id

            # Если ничего не найдено, используем 1 (администратор по умолчанию)
            self.logger.warning(f"Не удалось получить ID пользователя из сессии: {session}")
            return 1

        except Exception as e:
            self.logger.error(f"Ошибка получения ID пользователя: {e}")
            return 1

    # === Основные методы для работы с отчетами через процедуры ===

    def generate_report(self, report_type: str, params: Dict[str, Any]) -> ResultInfo:
        """Генерация отчета через процедуру universal_query"""
        try:
            # Подготавливаем параметры для universal_query
            prepared_params = self._prepare_universal_params(report_type, params)

            self.logger.debug(f"Вызов universal_query с параметрами: {prepared_params}")

            # Вызываем процедуру
            result = self.call_proc_list('universal_query', prepared_params)

            # Проверяем на ошибку
            if result and isinstance(result, list) and len(result) == 1:
                first_item = result[0]
                if isinstance(first_item, dict) and 'error' in first_item:
                    return ResultInfo(
                        result=[],
                        status=False,
                        err_message=first_item['error']
                    )

            return ResultInfo(result=result, status=True, err_message="")

        except Exception as e:
            error_msg = f"Ошибка генерации отчета {report_type}: {str(e)}"
            self.logger.error(error_msg)
            return ResultInfo(result=[], status=False, err_message=error_msg)

    def create_report(self, report_type: str, params: Dict[str, Any], data: Any) -> int:
        """Создание и сохранение отчета через процедуру create_report"""
        try:
            # Получаем ID текущего пользователя
            user_id = self.get_current_user_id()

            # Для месячных отчетов: определяем дату отчета
            if 'month_year_param' in params:
                month_year = params['month_year_param']
                # Используем конец месяца как дату отчета
                _, last_day = self._get_month_start_end_from_month_year(month_year)
                report_date = last_day.strftime('%Y-%m-%d')
            elif 'start_date_param' in params:
                end_date = params.get('end_date_param')
                if end_date:
                    # Используем конец месяца как дату отчета
                    end_dt = self._get_month_end(end_date)
                    report_date = end_dt.strftime('%Y-%m-%d')
                else:
                    report_date = datetime.now().strftime('%Y-%m-%d')
            else:
                report_date = datetime.now().strftime('%Y-%m-%d')

            doctor_id = params.get('doctor_id_param')
            if doctor_id:
                try:
                    doctor_id = int(doctor_id)
                except (ValueError, TypeError):
                    doctor_id = None

            parameters_json = json.dumps(params, ensure_ascii=False, default=str)
            data_json = json.dumps(data, ensure_ascii=False, default=str) if data else '[]'

            self.logger.info(f"Создание отчета: тип={report_type}, user_id={user_id}, doctor_id={doctor_id}")

            # Вызываем процедуру создания отчета
            result = self.call_proc('create_report', [
                report_type,
                report_date,
                doctor_id,
                parameters_json,
                user_id,  # Теперь это числовой ID, а не строка
                data_json
            ])

            if result and 'report_id' in result:
                report_id = result['report_id']
                self.logger.info(f"Создан отчет {report_id} типа {report_type}")
                return report_id
            else:
                raise Exception("Процедура не вернула ID отчета")

        except Exception as e:
            error_msg = str(e)
            self.logger.error(f"Ошибка создания отчета: {error_msg}")

            # Обработка ошибки дубликата
            if "уже существует" in error_msg or "1644" in error_msg or "Duplicate" in error_msg:
                duplicate_msg = self.check_report_duplicate(report_type, params)
                raise Exception(duplicate_msg or "Отчет с такими же параметрами уже существует")
            else:
                raise Exception(f'Ошибка создания отчета: {error_msg}')

    # === Вспомогательные методы для работы с датами и месяцами ===

    def _get_month_start(self, date_str: str) -> datetime:
        """Получить начало месяца для указанной даты"""
        try:
            if isinstance(date_str, str):
                # Пытаемся распарсить дату
                for fmt in ('%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y'):
                    try:
                        dt = datetime.strptime(date_str, fmt)
                        # Возвращаем первый день месяца
                        return dt.replace(day=1)
                    except ValueError:
                        continue
        except:
            pass

        # Если не удалось распарсить, возвращаем начало текущего месяца
        return datetime.now().replace(day=1)

    def _get_month_end(self, date_str: str) -> datetime:
        """Получить конец месяца для указанной даты"""
        try:
            if isinstance(date_str, str):
                # Пытаемся распарсить дату
                for fmt in ('%Y-%m-%d', '%d.%m.%Y', '%d/%m/%Y'):
                    try:
                        dt = datetime.strptime(date_str, fmt)
                        # Получаем первый день следующего месяца и отнимаем 1 день
                        if dt.month == 12:
                            next_month = dt.replace(year=dt.year + 1, month=1, day=1)
                        else:
                            next_month = dt.replace(month=dt.month + 1, day=1)
                        return next_month - timedelta(days=1)
                    except ValueError:
                        continue
        except:
            pass

        # Если не удалось распарсить, возвращаем конец текущего месяца
        today = datetime.now()
        if today.month == 12:
            next_month = today.replace(year=today.year + 1, month=1, day=1)
        else:
            next_month = today.replace(month=today.month + 1, day=1)
        return next_month - timedelta(days=1)

    def _get_month_start_end_from_month_year(self, month_year: str) -> tuple:
        """Получить начало и конец месяца из строки формата 'YYYY-MM'"""
        try:
            if '-' in month_year:
                year, month = map(int, month_year.split('-'))
                # Первый день месяца
                start_date = datetime(year, month, 1)
                # Последний день месяца
                last_day = calendar.monthrange(year, month)[1]
                end_date = datetime(year, month, last_day)
                return start_date, end_date
        except Exception as e:
            self.logger.error(f"Ошибка преобразования month_year: {month_year} - {e}")

        # По умолчанию возвращаем текущий месяц
        today = datetime.now()
        start_date = today.replace(day=1)
        last_day = calendar.monthrange(today.year, today.month)[1]
        end_date = today.replace(day=last_day)
        return start_date, end_date

    def _convert_month_year_to_dates(self, month_year: str) -> tuple:
        """Преобразовать month_year в start_date и end_date"""
        start_date, end_date = self._get_month_start_end_from_month_year(month_year)
        return start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')

    # === Остальные методы остаются без изменений ===

    def get_report_metadata(self, report_id: int) -> Dict[str, Any]:
        """Получение метаданных отчета через процедуру"""
        result = self.call_proc('get_report_metadata', [report_id])
        return result or {}

    def get_report_content(self, report_id: int) -> List[Dict[str, Any]]:
        """Получение содержимого отчета через процедуру"""
        result = self.call_proc('get_report_content', [report_id])

        if result and 'report_content' in result:
            try:
                content = json.loads(result['report_content'])
                return content if isinstance(content, list) else [content]
            except json.JSONDecodeError as e:
                self.logger.error(f"Ошибка декодирования JSON отчета {report_id}: {e}")
                return []
        return []

    def get_reports_list(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Получение списка отчетов через процедуру"""
        return self.call_proc_list('get_reports_list', [limit])

    def delete_report(self, report_id: int) -> bool:
        """Удаление отчета через процедуру"""
        result = self.call_proc('delete_report_proc', [report_id])
        return bool(result.get('success')) if result else False

    def get_report_stats(self, report_id: int) -> Dict[str, Any]:
        """Получение статистики отчета через процедуру"""
        result = self.call_proc('get_report_stats_proc', [report_id])
        return result or {'row_count': 0, 'column_count': 0, 'has_data': False}

    def check_report_duplicate(self, report_type: str, params: Dict[str, Any]) -> Optional[str]:
        """Проверка на дубликат отчета через процедуру"""
        try:
            # Для месячных отчетов: используем конец месяца как дату отчета
            if 'month_year_param' in params:
                month_year = params.get('month_year_param')
                if month_year:
                    # Получаем конец месяца
                    _, end_date = self._get_month_start_end_from_month_year(month_year)
                    report_date = end_date.strftime('%Y-%m-%d')
                else:
                    report_date = datetime.now().strftime('%Y-%m-%d')
            elif 'start_date_param' in params:
                end_date = params.get('end_date_param')
                if end_date:
                    # Округляем до конца месяца для проверки дубликата
                    end_dt = self._get_month_end(end_date)
                    report_date = end_dt.strftime('%Y-%m-%d')
                else:
                    report_date = datetime.now().strftime('%Y-%m-%d')
            else:
                report_date = datetime.now().strftime('%Y-%m-%d')

            doctor_id = params.get('doctor_id_param')
            if doctor_id:
                try:
                    doctor_id = int(doctor_id)
                except (ValueError, TypeError):
                    doctor_id = None

            parameters_json = json.dumps(params, ensure_ascii=False, default=str)

            result = self.call_proc('check_report_duplicate_proc', [
                report_type,
                report_date,
                doctor_id,
                parameters_json
            ])

            return result.get('duplicate_message') if result else None

        except Exception as e:
            self.logger.error(f"Ошибка проверки дубликата: {e}")
            return None

    def _prepare_universal_params(self, report_type: str, params: Dict[str, Any]) -> List[Any]:
        """Подготовка параметров для процедуры universal_query"""
        # Порядок параметров должен соответствовать процедуре
        param_order = [
            'query_type', 'diagnosis_param', 'doctor_id_param', 'start_date_param',
            'end_date_param', 'department_id_param', 'specialty_param',
            'start_year', 'start_month', 'end_year', 'end_month', 'days_count'
        ]

        all_params = {param: None for param in param_order}
        all_params['query_type'] = report_type

        # Маппинг названий параметров из формы к параметрам процедуры
        param_mapping = {
            'start_date_param': 'start_date_param',
            'end_date_param': 'end_date_param',
            'doctor_id_param': 'doctor_id_param',
            'diagnosis_param': 'diagnosis_param',
            'department_id_param': 'department_id_param',
            'specialty_param': 'specialty_param',
            'start_year': 'start_year',
            'start_month': 'start_month',
            'end_year': 'end_year',
            'end_month': 'end_month',
            'days_count': 'days_count'
        }

        for key, value in params.items():
            if key in param_mapping and param_mapping[key] in all_params:
                all_params[param_mapping[key]] = value

        # Преобразование типов данных
        for param_name in ['doctor_id_param', 'department_id_param', 'diagnosis_param',
                           'start_year', 'start_month', 'end_year', 'end_month', 'days_count']:
            if all_params[param_name] is not None and all_params[param_name] != '':
                try:
                    all_params[param_name] = int(all_params[param_name])
                except (ValueError, TypeError):
                    all_params[param_name] = None

        self.logger.debug(f"Подготовленные параметры для {report_type}: {all_params}")

        return [all_params[param] for param in param_order]

    def get_report_config(self, report_type: str) -> Optional[Dict[str, Any]]:
        """Получение конфигурации конкретного отчета"""
        return self.reports_config.get(report_type)

    def get_reports_config(self) -> Dict[str, Any]:
        """Получение конфигурации всех отчетов"""
        return self.reports_config

    def get_report_name(self, report_type: str) -> str:
        """Получение названия отчета по типу"""
        config = self.get_report_config(report_type)
        return config.get('name', report_type) if config else report_type

    def get_form_data(self) -> Dict[str, Any]:
        """Получение дополнительных данных для формы"""
        form_data = {
            'today': datetime.now().strftime('%Y-%m-%d'),
            'month_start': datetime.now().replace(day=1).strftime('%Y-%m-%d'),
            'month_end': self._get_month_end(datetime.now().strftime('%Y-%m-%d')).strftime('%Y-%m-%d'),
            'doctors': [],
            'departments': []
        }

        try:
            # Получаем врачей
            doctors_sql = "SELECT id_doctor, FIO, specializacia FROM Doctor ORDER BY FIO"
            doctors_result = select_list(doctors_sql, [])
            form_data['doctors'] = doctors_result or []

            # Получаем отделения
            dept_sql = "SELECT id_otdelenie, name_otd FROM otdelenie ORDER BY name_otd"
            dept_result = select_list(dept_sql, [])
            form_data['departments'] = dept_result or []

        except Exception as e:
            self.logger.error(f"Ошибка загрузки данных формы: {e}")

        return form_data