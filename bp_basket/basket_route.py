# basket_route.py
from datetime import datetime
from typing import List, Dict, Any, Optional
from database.select import call_procedure, call_procedure_dict


class BasketService:
    """Сервис для работы с корзиной назначений анализов через процедуры"""

    def call_proc(self, proc_name: str, params: list = None) -> dict:
        """Вызов процедуры, возвращающей одну запись"""
        if params is None:
            params = []

        param_dict = {f'param_{i}': param for i, param in enumerate(params)}
        result = call_procedure_dict(proc_name, param_dict)

        # Если результат - список, берем первый элемент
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
            # Преобразуем результаты в словари
            return [dict(r) if isinstance(r, dict) else r for r in result]
        return []

    def call_proc_scalar(self, proc_name: str, params: list = None):
        """Вызов процедуры, возвращающей скалярное значение"""
        result = self.call_proc(proc_name, params)
        if result:
            # Возвращаем первое значение из словаря
            values = list(result.values())
            return values[0] if values else None
        return None

    def call_proc_no_result(self, proc_name: str, params: list = None) -> bool:
        """Вызов процедуры без возврата результата"""
        if params is None:
            params = []

        try:
            self.call_proc(proc_name, params)
            return True
        except:
            return False

    def get_doctor_id_by_login(self, login: str) -> Optional[int]:
        """Получение ID врача по логину"""
        result = self.call_proc('get_doctor_id_by_login', [login])
        return result.get('doctor_id') if result else None

    def get_doctor_info_by_id(self, doctor_id: int) -> dict:
        """Получение информации о враче по ID"""
        return self.call_proc('get_doctor_info_by_id', [doctor_id])

    def get_all_analyses(self) -> List[dict]:
        """Получение всех анализов"""
        return self.call_proc_list('get_all_analyses')

    def get_doctor_patients(self, doctor_id: int) -> List[dict]:
        """Получение пациентов врача"""
        patients = self.call_proc_list('get_doctor_patients', [doctor_id])
        # Преобразуем паспорт в строку
        for patient in patients:
            if 'passport' in patient and patient['passport'] is not None:
                patient['passport'] = str(patient['passport'])
        return patients

    def get_patient_info_by_passport(self, passport: int) -> dict:
        """Получение информации о пациенте по паспорту"""
        result = self.call_proc('get_patient_info_by_passport', [passport])
        if result and 'passport' in result:
            result['passport'] = str(result['passport'])
        return result or {}

    def get_doctor_statistics_by_period(self, doctor_id: int, start_date: str, end_date: str) -> dict:
        """Получение статистики врача за период"""
        return self.call_proc('get_doctor_statistics_by_period', [doctor_id, start_date, end_date]) or {}

    def get_admin_statistics(self) -> dict:
        """Получение статистики для администратора"""
        return self.call_proc('get_admin_statistics') or {}

    def get_recent_appointments_by_doctor(self, doctor_id: int, limit: int = 5) -> List[dict]:
        """Получение последних назначений врача"""
        return self.call_proc_list('get_recent_appointments_by_doctor', [doctor_id, limit])

    def get_recent_appointments_for_admin(self, limit: int = 5) -> List[dict]:
        """Получение последних назначений для администратора"""
        return self.call_proc_list('get_recent_appointments_for_admin', [limit])

    def get_all_patients_for_admin(self) -> List[dict]:
        """Получение всех пациентов для администратора"""
        patients = self.call_proc_list('get_all_patients_for_admin')
        # Преобразуем паспорт в строку
        for patient in patients:
            if 'passport' in patient and patient['passport'] is not None:
                patient['passport'] = str(patient['passport'])
        return patients

    def get_patients_for_head_doctor(self, doctor_id: int) -> List[dict]:
        """Получение пациентов для главного врача"""
        patients = self.call_proc_list('get_patients_for_head_doctor', [doctor_id])
        # Преобразуем паспорт в строку
        for patient in patients:
            if 'passport' in patient and patient['passport'] is not None:
                patient['passport'] = str(patient['passport'])
        return patients

    def check_patient_exists(self, passport: int) -> bool:
        """Проверка существования пациента"""
        result = self.call_proc('check_patient_exists', [passport])
        return bool(result.get('exists_flag')) if result else False

    def check_head_doctor_patient(self, doctor_id: int, passport: int) -> bool:
        """Проверка пациента для главного врача"""
        result = self.call_proc('check_head_doctor_patient', [doctor_id, passport])
        return bool(result.get('patient_count', 0) > 0) if result else False

    def check_doctor_patient(self, doctor_id: int, passport: int) -> bool:
        """Проверка, что пациент принадлежит врачу"""
        result = self.call_proc('check_doctor_patient', [doctor_id, passport])
        return bool(result.get('patient_count', 0) > 0) if result else False

    def check_appointment_access(self, appointment_id: int, doctor_id: int) -> bool:
        """Проверка доступа к назначению"""
        result = self.call_proc('check_appointment_access', [appointment_id, doctor_id])
        return bool(result.get('has_access')) if result else False

    def get_appointment_details_by_id(self, appointment_id: int) -> dict:
        """Получение деталей назначения по ID"""
        return self.call_proc('get_appointment_details_by_id', [appointment_id]) or {}

    def get_appointment_items_by_id(self, appointment_id: int) -> List[dict]:
        """Получение элементов назначения по ID"""
        return self.call_proc_list('get_appointment_items_by_id', [appointment_id])

    def create_appointment_proc(self, patient_passport: int, doctor_id: int,
                                notes: str, urgency: str) -> dict:
        """Создание назначения"""
        return self.call_proc('create_appointment_proc',
                             [patient_passport, doctor_id, notes, urgency]) or {}

    def add_appointment_item_proc(self, appointment_id: int, analysis_id: int, quantity: int) -> dict:
        """Добавление элемента в назначение"""
        return self.call_proc('add_appointment_item_proc',
                             [appointment_id, analysis_id, quantity]) or {}

    def cancel_appointment_proc(self, appointment_id: int, user_id: int, user_role: str) -> dict:
        """Отмена назначения"""
        return self.call_proc('cancel_appointment_proc',
                             [appointment_id, user_id, user_role]) or {}

    def get_doctor_appointments_by_period(self, doctor_id: int, start_date: str,
                                         end_date: str, status: str = 'все') -> List[dict]:
        """Получение назначений врача за период"""
        return self.call_proc_list('get_doctor_appointments_by_period',
                                  [doctor_id, start_date, end_date, status])

    def get_all_appointments_for_admin(self) -> List[dict]:
        """Получение всех назначений для администратора"""
        return self.call_proc_list('get_all_appointments_for_admin')

    def get_analysis_by_id(self, analysis_id: int) -> dict:
        """Получение анализа по ID"""
        return self.call_proc('get_analysis_by_id', [analysis_id]) or {}

    def group_analyses_by_category(self, analyses: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """Группировка анализов по категориям"""
        categories = {}
        for analysis in analyses:
            category = analysis.get('category', 'Без категории')
            if category not in categories:
                categories[category] = []
            categories[category].append(analysis)

        return dict(sorted(categories.items()))

    def get_appointment_details_by_id_admin(self, appointment_id: int) -> dict:
        """Получение деталей назначения по ID для администратора"""
        # Пробуем получить из общего списка назначений
        all_appointments = self.get_all_appointments_for_admin()
        for appointment in all_appointments:
            if appointment.get('id_appointment') == appointment_id:
                return appointment

        # Если не нашли в общем списке, пробуем обычную процедуру
        return self.call_proc('get_appointment_details_by_id', [appointment_id]) or {}