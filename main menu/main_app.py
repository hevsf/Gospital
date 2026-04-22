import json
from flask import Flask, render_template, session, redirect, url_for, request

from bp_query.query_blueprint import blueprint_query
from bp_auth.access import group_required
from bp_auth.auth_model import blueprint_auth
from bp_doctor_privliege.medical_blueprint import blueprint_medical
from bp_report.report_blueprint import blueprint_reports
from bp_basket.basket_blueprint import blueprint_basket

app = Flask(__name__)
app.secret_key = 'dev-secret-key'


with open('../data/db_config.json') as f:
    app.config['db_config'] = json.load(f)

with open('../bp_auth/data/access.json') as f:
    app.config['access'] = json.load(f)


app.register_blueprint(blueprint_auth, url_prefix='/auth')
app.register_blueprint(blueprint_query, url_prefix='/query')
app.register_blueprint(blueprint_reports, url_prefix='/reports')
app.register_blueprint(blueprint_medical, url_prefix='/medical')
app.register_blueprint(blueprint_basket, url_prefix='/basket')

@app.before_request
def require_login_for_protected_routes():
    public_endpoints = {
        'system_exit',
        'static'
    }
    if not request.endpoint:
        return None
    if request.endpoint in public_endpoints or request.endpoint.startswith('auth_bp.'):
        return None

@app.route('/')
@group_required
def index():
    return render_template('index.html')

@app.route('/exit')
def system_exit():
    session.clear()
    return render_template('exit.html')

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5001, debug=True)