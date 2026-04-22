from flask import render_template, request, jsonify, flash, redirect, url_for, current_app, session
from bp_auth.access import group_required, report_permission, can_create_reports, can_view_reports, can_delete_reports
from flask import Blueprint
from datetime import datetime
import json
from bp_report.report_route import ReportService

blueprint_reports = Blueprint('bp_reports', __name__, template_folder='templates')


def get_report_service():
    """Создание экземпляра ReportService"""
    try:
        return ReportService()  # Без параметров
    except Exception as e:
        current_app.logger.error(f"Не удалось создать ReportService: {e}")
        return None


# Добавляем утилитные функции в контекст шаблонов
@blueprint_reports.context_processor
def utility_processor():
    return dict(
        can_create_reports=can_create_reports,
        can_view_reports=can_view_reports,
        can_delete_reports=can_delete_reports
    )


@blueprint_reports.route('/', methods=['GET', 'POST'])
@group_required
@report_permission('view')
def reports_main():
    """Главная страница отчетов"""
    try:
        # Получаем сервис через функцию
        report_service = get_report_service()
        if not report_service:
            flash('Ошибка инициализации сервиса отчетов', 'error')
            return render_template('reports_dynamic.html', reports={})

        # Получаем конфигурацию всех отчетов
        reports_config = report_service.get_reports_config()

        selected_report = request.form.get('report_name') or request.args.get('report_name')
        report_data = None
        results = None
        error = None
        date_errors = {}
        month_year_params = {}

        if selected_report:
            report_data = report_service.get_report_config(selected_report)

        if request.method == 'POST' and selected_report:
            # Проверяем права на создание отчетов
            if not can_create_reports():
                flash('У вас нет прав на создание отчетов', 'error')
                return redirect(url_for('bp_reports.reports_main'))

            current_app.logger.info(f"Создание отчета: {selected_report}")

            # СОЗДАЕМ user_input ЗДЕСЬ, ДО ЕГО ИСПОЛЬЗОВАНИЯ
            user_input = {'report_name': selected_report}

            try:
                # Собираем параметры из формы
                if report_data and 'params' in report_data:
                    for param in report_data['params']:
                        param_name = param['name']

                        # Обработка month_year_param
                        if param.get('type') == 'month_year':
                            month = request.form.get(f"{param_name}_month")
                            year = request.form.get(f"{param_name}_year")

                            if month and year:
                                month_year = f"{year}-{month}"
                                user_input[param_name] = month_year

                                # Сохраняем для отображения в форме
                                month_year_params[param_name] = {
                                    'month': month,
                                    'year': year,
                                    'full': month_year
                                }

                                # Преобразуем в start_date_param и end_date_param
                                # Используем функцию из report_service
                                if report_service:
                                    start_date, end_date = report_service._convert_month_year_to_dates(month_year)
                                    user_input['start_date_param'] = start_date
                                    user_input['end_date_param'] = end_date
                            else:
                                if param.get('required', False):
                                    error = f'Не указан обязательный параметр: {param["label"]}'
                                    flash(error, 'error')
                                    break
                            continue  # Пропускаем остальную обработку для month_year_param

                        # Существующая обработка других типов параметров
                        value = request.form.get(param_name)

                        # Проверка обязательных полей
                        if param.get('required', False) and not value:
                            error = f'Не указан обязательный параметр: {param["label"]}'
                            flash(error, 'error')
                            break

                        if value:
                            if param.get('type') == 'number':
                                try:
                                    # Преобразуем в int только если значение не пустое
                                    if value and value.strip():
                                        value = int(value)
                                    else:
                                        value = None
                                except ValueError:
                                    # Если преобразование не удалось, устанавливаем None для необязательных параметров
                                    if not param.get('required', False):
                                        value = None
                                    else:
                                        error = f'Некорректное значение для {param["label"]}'
                                        flash(error, 'error')
                                        break

                            elif param.get('type') == 'date':
                                # Проверяем формат даты
                                try:
                                    date_obj = datetime.strptime(value, '%Y-%m-%d')
                                    # Проверяем, что дата не в будущем
                                    today = datetime.now().date()
                                    if date_obj.date() > today:
                                        error = f'Дата "{param["label"]}" не может быть в будущем'
                                        flash(error, 'error')
                                        break
                                except ValueError:
                                    error = f'Некорректный формат даты для {param["label"]}. Используйте формат: ГГГГ-ММ-ДД'
                                    flash(error, 'error')
                                    break

                        user_input[param_name] = value

                if not error and not date_errors:
                    # ПРЕДВАРИТЕЛЬНАЯ ПРОВЕРКА НА ДУБЛИКАТ
                    duplicate_msg = report_service.check_report_duplicate(selected_report, user_input)
                    if duplicate_msg:
                        flash(duplicate_msg, 'error')
                    else:
                        # Генерируем отчет через процедуру
                        result_info = report_service.generate_report(selected_report, user_input)

                        current_app.logger.info(
                            f"Результат генерации: статус={result_info.status}, строк={len(result_info.result) if result_info.result else 0}")

                        if result_info.status:
                            results = result_info.result

                            try:
                                # Сохраняем отчет в базу данных через процедуру
                                report_id = report_service.create_report(selected_report, user_input, results)
                                flash(f'Отчет успешно создан и сохранен (ID: {report_id})', 'success')
                                return redirect(url_for('bp_reports.report_view', report_id=report_id))

                            except Exception as save_error:
                                error_msg = str(save_error)
                                flash(f'Ошибка: {error_msg}', 'error')
                                results = result_info.result

                                # Проверяем, это ошибка дубликата или другая ошибка
                                if "уже существует" in error_msg or "1644" in error_msg or "Duplicate" in error_msg:
                                    # Формируем красивое сообщение об ошибке
                                    try:
                                        # Пытаемся получить сообщение через метод сервиса
                                        duplicate_msg = report_service.check_report_duplicate(selected_report,
                                                                                              user_input)
                                        if duplicate_msg:
                                            flash(duplicate_msg, 'error')
                                    except Exception as msg_error:
                                        # Если не удалось, используем общее сообщение
                                        flash(error_msg, 'error')
                                else:
                                    flash(f'Ошибка сохранения отчета: {error_msg}', 'error')

                                # Показываем результаты для предпросмотра
                                results = result_info.result

                        else:
                            error = f'Ошибка выполнения: {result_info.err_message}'
                            flash(error, 'error')

            except Exception as e:
                error = f'Ошибка при создании отчета: {str(e)}'
                flash(error, 'error')
                current_app.logger.error(f"Ошибка: {str(e)}")

        elif request.method == 'GET' and selected_report and report_data:
            # Для GET запроса подготавливаем user_input для формы
            user_input = {'report_name': selected_report}

            # Заполняем month_year_params из query string если есть
            if report_data and 'params' in report_data:
                for param in report_data['params']:
                    param_name = param['name']

                    if param.get('type') == 'month_year':
                        month_year = request.args.get(param_name)
                        if month_year:
                            user_input[param_name] = month_year
                            year, month = month_year.split('-') if '-' in month_year else (None, None)
                            if year and month:
                                month_year_params[param_name] = {
                                    'month': month,
                                    'year': year,
                                    'full': month_year
                                }

        # Получаем дополнительные данные для формы
        form_data = report_service.get_form_data()

        # Добавляем данные для month_year параметра
        current_date = datetime.now()
        form_data['current_year'] = current_date.year
        form_data['current_month'] = current_date.strftime('%m')
        form_data['years'] = list(range(current_date.year - 5, current_date.year + 1))
        form_data['months'] = [
            {'value': '01', 'name': 'Январь'},
            {'value': '02', 'name': 'Февраль'},
            {'value': '03', 'name': 'Март'},
            {'value': '04', 'name': 'Апрель'},
            {'value': '05', 'name': 'Май'},
            {'value': '06', 'name': 'Июнь'},
            {'value': '07', 'name': 'Июль'},
            {'value': '08', 'name': 'Август'},
            {'value': '09', 'name': 'Сентябрь'},
            {'value': '10', 'name': 'Октябрь'},
            {'value': '11', 'name': 'Ноябрь'},
            {'value': '12', 'name': 'Декабрь'}
        ]

        return render_template('reports_dynamic.html',
                               reports=reports_config,
                               selected_report=selected_report,
                               report_data=report_data,
                               results=results,
                               error=error,
                               date_errors=date_errors,
                               form_data=form_data,
                               month_year_params=month_year_params,
                               today=datetime.now().strftime('%Y-%m-%d'),
                               user_input=user_input if 'user_input' in locals() else {})

    except Exception as e:
        current_app.logger.error(f"Ошибка в reports_main: {str(e)}", exc_info=True)
        flash(f'Ошибка: {str(e)}', 'error')
        return render_template('reports_dynamic.html',
                               reports={},
                               selected_report=None,
                               report_data=None,
                               results=None,
                               error=str(e),
                               date_errors={},
                               form_data={},
                               month_year_params={},
                               today=datetime.now().strftime('%Y-%m-%d'),
                               user_input={})


# Остальные маршруты остаются без изменений
@blueprint_reports.route('/view/<int:report_id>', methods=['GET'])
@group_required
@report_permission('view')
def report_view(report_id):
    """Просмотр сохраненного отчета"""
    try:
        report_service = get_report_service()
        if not report_service:
            flash('Ошибка инициализации сервиса', 'error')
            return redirect(url_for('bp_reports.reports_main'))

        # Получаем метаданные отчета через процедуру
        metadata = report_service.get_report_metadata(report_id)
        if not metadata:
            flash('Отчет не найден', 'error')
            return redirect(url_for('bp_reports.reports_main'))

        # Получаем данные отчета через процедуру
        report_data = report_service.get_report_content(report_id)

        # Получаем статистику отчета через процедуру
        stats = report_service.get_report_stats(report_id)

        # Получаем название отчета по типу
        report_type = metadata.get('report_type', '')
        report_name = report_service.get_report_name(report_type)

        # Логируем для отладки
        current_app.logger.info(f"Просмотр отчета {report_id}: тип={report_type}, строк={stats.get('row_count', 0)}")

        return render_template('report_view.html',
                               metadata=metadata,
                               data=report_data,
                               stats=stats,
                               report_name=report_name)

    except Exception as e:
        current_app.logger.error(f"Ошибка при загрузке отчета: {str(e)}", exc_info=True)
        flash(f'Ошибка при загрузке отчета: {str(e)}', 'error')
        return redirect(url_for('bp_reports.reports_main'))


@blueprint_reports.route('/list', methods=['GET'])
@group_required
@report_permission('view')
def reports_list():
    """Список всех отчетов"""
    try:
        report_service = get_report_service()
        if not report_service:
            flash('Ошибка инициализации сервиса', 'error')
            return redirect(url_for('bp_reports.reports_main'))

        reports = report_service.get_reports_list()
        # Получаем статистику для каждого отчета
        stats = {}
        for report in reports:
            if isinstance(report, dict) and 'report_id' in report:
                stats[report['report_id']] = report_service.get_report_stats(report['report_id'])

        return render_template('reports_list.html',
                               reports=reports,
                               stats=stats,
                               report_service=report_service)
    except Exception as e:
        flash(f'Ошибка при загрузке списка отчетов: {str(e)}', 'error')
        return redirect(url_for('bp_reports.reports_main'))


@blueprint_reports.route('/preview', methods=['POST'])
@group_required
@report_permission('view')
def report_preview():
    """Предпросмотр отчета без сохранения"""
    try:
        report_service = get_report_service()
        if not report_service:
            return jsonify({'success': False, 'error': 'Ошибка инициализации сервиса'})

        report_name = request.form.get('report_name')
        user_input = {'report_name': report_name}

        reports_config = report_service.get_reports_config()
        report_data = reports_config.get(report_name)

        if not report_data:
            return jsonify({'success': False, 'error': 'Отчет не найден'})

        if 'params' in report_data:
            for param in report_data['params']:
                param_name = param['name']
                if param.get('type') == 'month_year':
                    month = request.form.get(f"{param_name}_month")
                    year = request.form.get(f"{param_name}_year")
                    if month and year:
                        user_input[param_name] = f"{year}-{month}"
                        # Преобразуем в start_date_param и end_date_param
                        start_date, end_date = report_service._convert_month_year_to_dates(f"{year}-{month}")
                        user_input['start_date_param'] = start_date
                        user_input['end_date_param'] = end_date
                else:
                    user_input[param_name] = request.form.get(param_name, '')

        result_info = report_service.generate_report(report_name, user_input)

        if not result_info.status:
            return jsonify({'success': False, 'error': result_info.err_message})

        return jsonify({
            'success': True,
            'data': result_info.result,
            'count': len(result_info.result) if isinstance(result_info.result, list) else 0
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@blueprint_reports.route('/delete/<int:report_id>', methods=['POST'])
@group_required
@report_permission('delete')
def report_delete(report_id):
    """Удаление отчета"""
    try:
        report_service = get_report_service()
        if not report_service:
            flash('Ошибка инициализации сервиса', 'error')
            return redirect(url_for('bp_reports.reports_list'))

        success = report_service.delete_report(report_id)
        if success:
            flash('Отчет успешно удален', 'success')
    except Exception as e:
        flash(f'Ошибка при удалении отчета: {str(e)}', 'error')
    return redirect(url_for('bp_reports.reports_list'))


@blueprint_reports.app_template_filter('from_json')
def from_json_filter(value):
    """Фильтр для преобразования JSON строки в объект Python"""
    if not value:
        return {}
    try:
        if isinstance(value, str):
            return json.loads(value)
        return value
    except (json.JSONDecodeError, TypeError):
        return {}