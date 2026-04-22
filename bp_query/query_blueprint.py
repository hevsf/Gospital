import os
import json
from flask import Blueprint, render_template, request, jsonify
from database.sql_provider import SQLProvider
from bp_auth.access import group_required
from .model_route import model_route

blueprint_query = Blueprint('bp_query', __name__, template_folder='templates')
provider = SQLProvider(os.path.join(os.path.dirname(__file__), 'sql'))


# Загрузка запросов из JSON файла
def load_queries():
    # Путь к файлу queries.json в корне проекта в папке data
    json_path = os.path.join(os.path.dirname(__file__), 'data', 'queries.json')
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Файл {json_path} не найден")
        return {}
    except json.JSONDecodeError:
        print(f"Ошибка чтения JSON файла {json_path}")
        return {}


QUERIES = load_queries()


@blueprint_query.route('/', methods=['GET', 'POST'])
@group_required
def query_main():
    """Главная страница работы с запросами - только для медперсонала"""

    selected_query = request.form.get('query_name') or request.args.get('query_name')

    # Получаем данные выбранного запроса
    query_data = None
    if selected_query:
        query_data = QUERIES.get(selected_query)

    results = None
    error = None

    if request.method == 'POST' and selected_query:
        user_input = {'query_name': selected_query}

        # Собираем параметры из формы
        if query_data and 'params' in query_data:
            for param in query_data['params']:
                param_name = param['name']
                value = request.form.get(param_name)
                if param.get('required', False) and not value:
                    error = f'Не указан обязательный параметр: {param["label"]}'
                    break
                user_input[param_name] = value

        if not error:
            # Выполняем запрос
            result_info = model_route(provider, user_input)
            if result_info.status:
                results = result_info.result
            else:
                error = f'Ошибка выполнения: {result_info.err_message}'

    return render_template('query_dynamic.html',
                           queries=QUERIES,
                           selected_query=selected_query,
                           query_data=query_data,
                           results=results,
                           error=error)


@blueprint_query.route('/api/query', methods=['POST'])
@group_required
def query_api():
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'status': False,
                'error': 'Требуется JSON данные'
            }), 400

        result_info = model_route(provider, data)

        return jsonify({
            'status': result_info.status,
            'data': result_info.result,
            'error': result_info.err_message
        })

    except Exception as e:
        return jsonify({
            'status': False,
            'error': f'Ошибка сервера: {str(e)}'
        }), 500