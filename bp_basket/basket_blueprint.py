from flask import Blueprint, render_template, request, session, redirect, url_for, current_app, jsonify
from bp_basket.basket_route import BasketService
from bp_auth.access import group_required
import traceback
from datetime import datetime
import inspect

blueprint_basket = Blueprint('bp_basket', __name__, template_folder='templates')


def get_basket_service():
    """Создание экземпляра BasketService"""
    try:
        return BasketService()
    except Exception as e:
        current_app.logger.error(f"Не удалось создать BasketService: {e}")
        return None


@blueprint_basket.route('/')
@group_required
def basket_index():
    """Главная страница корзины назначений"""
    try:
        user_login = session.get('user_id')
        user_role = session.get('user_group') or session.get('role')

        if not user_login:
            return redirect(url_for('bp_auth.login'))

        basket_service = get_basket_service()
        if not basket_service:
            return render_template('error.html', message='Ошибка инициализации сервиса')

        # Для администратора
        if user_role == 'admin':
            doctor_info = {
                'id': 0,
                'name': 'Администратор',
                'specialization': 'Системный администратор'
            }

            try:
                stats = basket_service.get_admin_statistics() or {}
                recent_appointments = basket_service.get_recent_appointments_for_admin(5)
            except Exception as e:
                current_app.logger.error(f"Ошибка получения данных для администратора: {e}")
                stats = {'total_appointments': 0, 'scheduled': 0, 'completed': 0, 'draft': 0, 'cancelled': 0}
                recent_appointments = []

            if not stats:
                stats = {'total_appointments': 0, 'scheduled': 0, 'completed': 0, 'draft': 0, 'cancelled': 0}

            return render_template('basket_index.html',
                                   doctor=doctor_info,
                                   stats=stats,
                                   recent_appointments=recent_appointments,
                                   title='Корзина назначений')

        else:
            # Для врачей
            doctor_id = basket_service.get_doctor_id_by_login(user_login)
            if not doctor_id:
                return render_template('error.html', message='Врач не найден в системе')

            # Получаем информацию о враче
            doctor_info = basket_service.get_doctor_info_by_id(doctor_id)
            if not doctor_info:
                return render_template('error.html', message='Информация о враче не найдена')

            # Получаем статистику
            stats = basket_service.get_doctor_statistics_by_period(
                doctor_id,
                '2000-01-01',
                datetime.now().strftime('%Y-%m-%d')
            )

            if not stats:
                stats = {'total_appointments': 0, 'scheduled': 0, 'completed': 0, 'draft': 0, 'cancelled': 0}

            # Получаем последние назначения
            recent_appointments = basket_service.get_recent_appointments_by_doctor(doctor_id, 5)

            return render_template('basket_index.html',
                                   doctor=doctor_info,
                                   stats=stats,
                                   recent_appointments=recent_appointments,
                                   title='Корзина назначений')

    except Exception as e:
        current_app.logger.error(f"Error in basket_index: {str(e)}")
        traceback.print_exc()
        return render_template('error.html', message=f'Ошибка загрузки страницы: {str(e)}')


@blueprint_basket.route('/analyses')
@group_required
def analyses_list():
    """Список всех анализов"""
    try:
        user_login = session.get('user_id')
        user_role = session.get('user_group') or session.get('role')

        basket_service = get_basket_service()
        if not basket_service:
            return render_template('error.html', message='Ошибка инициализации сервиса')

        try:
            analyses = basket_service.get_all_analyses()
            if analyses:
                categories = basket_service.group_analyses_by_category(analyses)
            else:
                analyses = []
                categories = {}
        except Exception as e:
            current_app.logger.error(f"Ошибка получения анализов: {e}")
            analyses = []
            categories = {}

        # Получаем ID врача
        doctor_id = None
        if user_role != 'admin':
            doctor_id = basket_service.get_doctor_id_by_login(user_login)

        # Получаем пациентов
        patients = []
        if user_role == 'admin':
            patients = basket_service.get_all_patients_for_admin()
        elif user_role == 'head' and doctor_id:
            patients = basket_service.get_patients_for_head_doctor(doctor_id)
        elif doctor_id:
            patients = basket_service.get_doctor_patients(doctor_id)

        # Получаем выбранного пациента
        selected_patient_info = None
        selected_patient_passport = session.get('selected_patient')
        if selected_patient_passport:
            try:
                selected_patient_info = basket_service.get_patient_info_by_passport(int(selected_patient_passport))
            except Exception as e:
                current_app.logger.error(f"Ошибка получения информации о пациенте: {e}")
                selected_patient_info = None

        basket = session.get('appointment_basket', [])

        return render_template('analyses.html',
                               categories=categories,
                               patients=patients,
                               selected_patient=selected_patient_info,
                               basket=basket,
                               basket_total=0,
                               title='Назначение анализов')

    except Exception as e:
        current_app.logger.error(f"Error in analyses_list: {str(e)}")
        traceback.print_exc()
        return render_template('error.html', message=f'Ошибка загрузки анализов: {str(e)}')


@blueprint_basket.route('/select_patient', methods=['POST'])
@group_required
def select_patient():
    """Выбор пациента для назначения"""
    try:
        passport = request.form.get('passport')
        user_login = session.get('user_id')
        user_role = session.get('user_group') or session.get('role')

        if not passport or not user_login:
            return jsonify({'success': False, 'message': 'Неверные данные'})

        try:
            passport_int = int(passport)
        except:
            return jsonify({'success': False, 'message': 'Неверный формат паспорта'})

        basket_service = get_basket_service()
        if not basket_service:
            return jsonify({'success': False, 'message': 'Ошибка инициализации сервиса'})

        if user_role == 'admin':
            # Администратор - проверяем существование
            exists = basket_service.check_patient_exists(passport_int)
            if not exists:
                return jsonify({'success': False, 'message': 'Пациент не найден'})
        else:
            # Получаем ID врача
            doctor_id = basket_service.get_doctor_id_by_login(user_login)
            if not doctor_id:
                return jsonify({'success': False, 'message': 'Врач не найден'})

            # Проверяем доступ в зависимости от роли
            if user_role == 'head':
                has_access = basket_service.check_head_doctor_patient(doctor_id, passport_int)
            else:
                has_access = basket_service.check_doctor_patient(doctor_id, passport_int)

            if not has_access:
                return jsonify({'success': False, 'message': 'Пациент не найден или нет доступа'})

        # Сохраняем в сессию
        session['selected_patient'] = passport
        session.modified = True

        # Получаем информацию о пациенте
        patient_info = basket_service.get_patient_info_by_passport(passport_int)

        return jsonify({
            'success': True,
            'message': 'Пациент выбран',
            'patient': patient_info
        })

    except Exception as e:
        current_app.logger.error(f"Error in select_patient: {str(e)}")
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Ошибка при выборе пациента: {str(e)}'})


@blueprint_basket.route('/add_to_basket', methods=['POST'])
@group_required
def add_to_basket():
    """Добавление анализа в корзину"""
    try:
        if 'selected_patient' not in session:
            return jsonify({'success': False, 'message': 'Сначала выберите пациента'})

        analysis_id = int(request.form.get('analysis_id', 0))

        if not analysis_id:
            return jsonify({'success': False, 'message': 'Не указан анализ'})

        basket_service = get_basket_service()
        if not basket_service:
            return jsonify({'success': False, 'message': 'Ошибка инициализации сервиса'})

        # Получаем информацию об анализе
        analysis = basket_service.get_analysis_by_id(analysis_id)

        if not analysis:
            return jsonify({'success': False, 'message': 'Анализ не найден'})

        # Создаем элемент корзины
        basket_item = {
            'analysis_id': analysis['id_analysis'],
            'analysis_name': analysis['analysis_name'],
            'analysis_code': analysis['analysis_code'],
            'category': analysis['category'],
            'quantity': 1,
            'price': 0
        }

        # Получаем текущую корзину
        basket = session.get('appointment_basket', [])

        # Проверяем, есть ли уже такой анализ в корзине
        found = False
        for item in basket:
            if item['analysis_id'] == analysis_id:
                item['quantity'] += 1
                found = True
                break

        # Если не нашли, добавляем новый элемент
        if not found:
            basket.append(basket_item)

        # Сохраняем в сессию
        session['appointment_basket'] = basket
        session.modified = True

        return jsonify({
            'success': True,
            'message': 'Анализ добавлен в корзину',
            'basket_count': len(basket)
        })

    except Exception as e:
        current_app.logger.error(f"Error in add_to_basket: {str(e)}")
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Ошибка при добавлении в корзину: {str(e)}'})


@blueprint_basket.route('/remove_from_basket/<int:analysis_id>', methods=['GET', 'POST'])
@group_required
def remove_from_basket(analysis_id):
    """Удаление анализа из корзины"""
    try:
        basket = session.get('appointment_basket', [])

        # Фильтруем корзину
        new_basket = [item for item in basket if item['analysis_id'] != analysis_id]

        # Сохраняем новую корзину
        session['appointment_basket'] = new_basket
        session.modified = True

        return jsonify({
            'success': True,
            'message': 'Анализ удален из корзины',
            'basket_count': len(new_basket)
        })

    except Exception as e:
        current_app.logger.error(f"Error in remove_from_basket: {str(e)}")
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Ошибка при удалении из корзины: {str(e)}'})


@blueprint_basket.route('/create_appointment', methods=['POST'])
@group_required
def create_appointment():
    """Создание назначения через процедуру"""
    try:
        user_login = session.get('user_id')
        patient_passport = session.get('selected_patient')
        basket = session.get('appointment_basket', [])
        notes = request.form.get('notes', '')
        urgency = request.form.get('urgency', 'обычная')

        current_app.logger.debug(f"Создание назначения для паспорта: {patient_passport}")
        current_app.logger.debug(f"Корзина: {len(basket)} элементов")

        if not patient_passport:
            return jsonify({'success': False, 'message': 'Не выбран пациент'})

        if not basket:
            return jsonify({'success': False, 'message': 'Корзина пуста'})

        user_role = session.get('user_group') or session.get('role')

        basket_service = get_basket_service()
        if not basket_service:
            return jsonify({'success': False, 'message': 'Ошибка инициализации сервиса'})

        # Получаем ID врача
        doctor_id = 0  # По умолчанию 0 для администратора
        if user_role != 'admin':
            doctor_id = basket_service.get_doctor_id_by_login(user_login)
            if doctor_id is None:
                return jsonify({'success': False, 'message': 'Врач не найден'})

        current_app.logger.debug(f"Doctor ID: {doctor_id}, Patient Passport: {patient_passport}")

        # Создаем назначение через процедуру
        result = basket_service.create_appointment_proc(
            int(patient_passport),
            doctor_id,
            notes,
            urgency
        )

        current_app.logger.debug(f"Результат создания назначения: {result}")

        # Проверяем результат
        if not result:
            return jsonify({'success': False, 'message': 'Процедура не вернула результат'})

        if 'appointment_id' not in result:
            error_msg = result.get('message', 'Не удалось создать назначение')
            return jsonify({'success': False, 'message': error_msg})

        appointment_id = result['appointment_id']
        current_app.logger.debug(f"Назначение создано, ID: {appointment_id}")

        # Добавляем элементы назначения
        for item in basket:
            basket_service.add_appointment_item_proc(
                appointment_id,
                item['analysis_id'],
                item.get('quantity', 1)
            )

        # Очищаем сессию
        session.pop('selected_patient', None)
        session.pop('appointment_basket', None)
        session.modified = True

        return jsonify({
            'success': True,
            'message': f'Назначение #{appointment_id} успешно создано',
            'appointment_id': appointment_id
        })

    except Exception as e:
        current_app.logger.error(f"Error in create_appointment: {str(e)}")
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Ошибка при создании назначения: {str(e)}'})


@blueprint_basket.route('/history')
@group_required
def appointment_history():
    """История назначений через процедуры"""
    try:
        user_login = session.get('user_id')
        user_role = session.get('user_group') or session.get('role')

        if not user_login:
            return redirect(url_for('bp_auth.login'))

        basket_service = get_basket_service()
        if not basket_service:
            return render_template('error.html', message='Ошибка инициализации сервиса')

        # Получаем назначения в зависимости от роли
        if user_role == 'admin':
            appointments = basket_service.get_all_appointments_for_admin()
            stats = basket_service.get_admin_statistics()
        else:
            # Получаем ID врача
            doctor_id = basket_service.get_doctor_id_by_login(user_login)
            if not doctor_id:
                return redirect(url_for('bp_auth.login'))
                
            appointments = basket_service.get_doctor_appointments_by_period(
                doctor_id,
                '2000-01-01',
                datetime.now().strftime('%Y-%m-%d'),
                'все'
            )

            stats = basket_service.get_doctor_statistics_by_period(
                doctor_id,
                '2000-01-01',
                datetime.now().strftime('%Y-%m-%d')
            )

        if not stats:
            stats = {'total_appointments': 0, 'scheduled': 0, 'completed': 0, 'draft': 0, 'cancelled': 0}

        return render_template('appointment_history.html',
                               appointments=appointments,
                               stats=stats,
                               title='История назначений')

    except Exception as e:
        current_app.logger.error(f"Error in appointment_history: {str(e)}")
        traceback.print_exc()
        return render_template('error.html', message=f'Ошибка загрузки истории: {str(e)}')


@blueprint_basket.route('/details/<int:appointment_id>')
@group_required
def appointment_details(appointment_id):
    """Детали назначения через процедуры"""
    try:
        user_login = session.get('user_id')
        user_role = session.get('user_group') or session.get('role')

        if not user_login:
            return redirect(url_for('bp_auth.login'))

        basket_service = get_basket_service()
        if not basket_service:
            return render_template('error.html', message='Ошибка инициализации сервиса')

        # Для администратора используем специальный метод
        if user_role == 'admin':
            appointment = basket_service.get_appointment_details_by_id_admin(appointment_id)
        else:
            # Для врачей обычная логика
            doctor_id = basket_service.get_doctor_id_by_login(user_login)
            if not doctor_id:
                return redirect(url_for('bp_auth.login'))

            # Проверяем доступ через процедуру
            has_access = basket_service.check_appointment_access(appointment_id, doctor_id)

            if not has_access:
                return render_template('error.html', message='Доступ запрещен')

            # Получаем информацию о назначении
            appointment = basket_service.get_appointment_details_by_id(appointment_id)

        if not appointment:
            return render_template('error.html', message='Назначение не найдено')

        # Получаем элементы назначения
        items = basket_service.get_appointment_items_by_id(appointment_id)

        return render_template('appointment_details.html',
                               appointment=appointment,
                               items=items,
                               title=f'Назначение #{appointment_id}')

    except Exception as e:
        current_app.logger.error(f"Error in appointment_details: {str(e)}")
        traceback.print_exc()
        return render_template('error.html', message=f'Ошибка загрузки деталей назначения: {str(e)}')

@blueprint_basket.route('/cancel_appointment/<int:appointment_id>', methods=['POST'])
@group_required
def cancel_appointment(appointment_id):
    """Отмена назначения через универсальную процедуру"""
    try:
        user_login = session.get('user_id')
        user_role = session.get('user_group') or session.get('role')

        if not user_login:
            return jsonify({'success': False, 'message': 'Необходима авторизация'})

        basket_service = get_basket_service()
        if not basket_service:
            return jsonify({'success': False, 'message': 'Ошибка инициализации сервиса'})

        # Получаем ID пользователя
        user_id = 0  # Для администратора
        if user_role != 'admin':
            user_id = basket_service.get_doctor_id_by_login(user_login)
            if user_id is None:
                return jsonify({'success': False, 'message': 'Пользователь не найден'})

        # Используем универсальную процедуру отмены
        result = basket_service.cancel_appointment_proc(appointment_id, user_id, user_role)

        if result and 'success' in result:
            return jsonify({
                'success': bool(result['success']),
                'message': result.get('message', '')
            })

        return jsonify({'success': False, 'message': 'Не удалось отменить назначение'})

    except Exception as e:
        current_app.logger.error(f"Error in cancel_appointment: {str(e)}")
        traceback.print_exc()
        return jsonify({'success': False, 'message': f'Ошибка при отмене назначения: {str(e)}'})


@blueprint_basket.route('/clear_basket')
@group_required
def clear_basket():
    """Очистка корзины"""
    if 'appointment_basket' in session:
        session.pop('appointment_basket')
        session.modified = True

    return jsonify({
        'success': True,
        'message': 'Корзина очищена'
    })


@blueprint_basket.route('/clear_patient')
@group_required
def clear_patient():
    """Очистка выбранного пациента"""
    if 'selected_patient' in session:
        session.pop('selected_patient')
        session.modified = True

    return jsonify({'success': True, 'message': 'Пациент очищен'})


@blueprint_basket.route('/clear_session')
@group_required
def clear_session():
    """Очистка всей сессии корзины"""
    keys_to_remove = ['selected_patient', 'appointment_basket']
    for key in keys_to_remove:
        if key in session:
            session.pop(key)

    session.modified = True
    return jsonify({'success': True, 'message': 'Сессия корзины очищена'})


@blueprint_basket.route('/get_basket_info')
@group_required
def get_basket_info():
    """Получение информации о корзине"""
    basket = session.get('appointment_basket', [])
    items_count = len(basket)

    return jsonify({
        'success': True,
        'basket_count': items_count,
        'basket': basket
    })