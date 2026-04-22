from functools import wraps
import json
import os

from flask import session, redirect, url_for, current_app, request, render_template

# Загружаем права доступа
with open(os.path.join(os.path.dirname(__file__), 'data', 'access.json')) as f:
    access_data = json.load(f)

# Загружаем запреты
deny_file_path = os.path.join(os.path.dirname(__file__), 'data', 'deny.json')
if os.path.exists(deny_file_path):
    with open(deny_file_path) as f:
        deny_data = json.load(f)
else:
    deny_data = {}


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_group" in session:
            return func(*args, **kwargs)
        else:
            return redirect(url_for("bp_auth.login"))

    return wrapper


def group_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_group" in session:
            user_role = session.get('user_group')
            if '.' not in request.endpoint:
                return func(*args, **kwargs)

            # Проверяем базовый доступ к модулю
            module = request.endpoint.split('.')[0]
            if user_role in access_data and module in access_data[user_role]:
                return func(*args, **kwargs)
            else:
                # Возвращаем кастомную страницу 403
                return render_template('403.html'), 403
        return redirect(url_for("bp_auth.login"))

    return wrapper


def check_permission(action):
    """Проверка прав (можно использовать в шаблонах)"""
    if "user_group" not in session:
        return False

    user_role = session.get('user_group')

    # Проверяем запреты
    if user_role in deny_data and action in deny_data[user_role]:
        return False

    return True


def permission_required(*actions):
    """Декоратор для проверки разрешений"""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if "user_group" not in session:
                return redirect(url_for("bp_auth.login"))

            user_role = session.get('user_group')

            # Проверяем каждое требуемое действие
            for action in actions:
                if user_role in deny_data and action in deny_data[user_role]:
                    # Возвращаем кастомную страницу 403
                    return render_template('403.html',
                                           error_message=f"У вас нет прав на выполнение действия: {action}"), 403

            return func(*args, **kwargs)

        return wrapper

    return decorator


def report_permission(action='view'):
    """Специализированный декоратор для отчетов"""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if "user_group" not in session:
                return redirect(url_for("bp_auth.login"))

            user_role = session.get('user_group')
            action_key = f"bp_reports:{action}"

            # Проверяем запреты
            if user_role in deny_data and action_key in deny_data[user_role]:
                if action == 'create':
                    error_msg = "У вас нет прав на создание отчетов"
                elif action == 'delete':
                    error_msg = "У вас нет прав на удаление отчетов"
                elif action == 'view':
                    error_msg = "У вас нет прав на просмотр отчетов"
                elif action == 'export':
                    error_msg = "У вас нет прав на экспорт отчетов"
                else:
                    error_msg = "У вас нет прав на выполнение этого действия"

                # Возвращаем кастомную страницу 403
                return render_template('403.html', error_message=error_msg), 403

            return func(*args, **kwargs)

        return wrapper

    return decorator


# Утилитные функции для шаблонов
def can_create_reports():
    return check_permission("bp_reports:create")


def can_view_reports():
    return check_permission("bp_reports:view")


def can_delete_reports():
    return check_permission("bp_reports:delete")


def can_export_reports():
    return check_permission("bp_reports:export")