import os
from flask import Blueprint, render_template, request, session, redirect, url_for
from bp_auth.auth_route import access_route
from database.sql_provider import SQLProvider

blueprint_auth = Blueprint('bp_auth', __name__, template_folder='templates', static_folder='static')
provider = SQLProvider(os.path.join(os.path.dirname(__file__), 'sql'))


@blueprint_auth.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')

    login_input = request.form.get('login')
    password_input = request.form.get('password')

    if not login_input or not password_input:
        return render_template('login.html', error='Введите логин и пароль')

    user_input = {
        'login': login_input,
        'password': password_input
    }
    result_info = access_route(provider, user_input)

    if result_info.status and result_info.result:
        user = result_info.result[0]  # combined_result теперь список словарей, берем первый

        # Проверяем наличие ключей с безопасным доступом
        user_login = user.get('login') or user.get('user_login') or user.get('username')
        user_role = user.get('role') or user.get('user_role')

        if not user_login or not user_role:
            return render_template('login.html', error='Ошибка формата данных пользователя')

        session['user_id'] = user_login
        session['user_group'] = user_role
        session['logged_in'] = True
        session['role'] = user_role

        if user_role == 'patient':
            session['passport'] = user.get('patient_passport')
        else:
            session['doctor_id'] = user.get('doctor_id')

        return redirect(url_for('index'))

    error_msg = result_info.err_message or 'Неверный логин или пароль'
    return render_template('login.html', error=error_msg)


@blueprint_auth.route('/logout', methods=['GET'])
def logout():
    session.clear()
    return redirect(url_for('bp_auth.login'))