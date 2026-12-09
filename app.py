import os
import json
import requests
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, make_response
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)

from flask_mail import Mail, Message
from cv_parser import parse_cv_with_cursor
from i18n import DEFAULT_LANG, normalize_lang, t, pick_localized
from services import (
    load_services,
    create_service,
    update_service,
    delete_service,
    reorder_services,
    get_service,
    render_description_html,
    excerpt,
)

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-me-in-production')

UPLOAD_FOLDER = 'uploads'
DATA_FILE = 'data/cv.json'
ALLOWED_EXTENSIONS = {'docx', 'pdf'}
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'admin123')
RECAPTCHA_SITE_KEY = os.environ.get('RECAPTCHA_SITE_KEY')
RECAPTCHA_SECRET_KEY = os.environ.get('RECAPTCHA_SECRET_KEY')

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB

# Flask-Mail configuration (similar to BridgeSpace)
app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.environ.get('MAIL_PORT', '587'))
app.config['MAIL_USE_TLS'] = os.environ.get('MAIL_USE_TLS', 'true').lower() == 'true'
app.config['MAIL_USE_SSL'] = os.environ.get('MAIL_USE_SSL', 'false').lower() == 'true'
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_DEFAULT_SENDER', app.config.get('MAIL_USERNAME'))

mail = Mail(app)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def load_cv_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None

def save_cv_data(data):
    os.makedirs('data', exist_ok=True)
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def resolve_lang():
    """Prefer ?lang=, then cookie, then default."""
    qs = request.args.get('lang')
    if qs:
        return normalize_lang(qs)
    cookie = request.cookies.get('lang')
    if cookie:
        return normalize_lang(cookie)
    return DEFAULT_LANG


def apply_lang_cookie(response, lang):
    response.set_cookie('lang', lang, max_age=60 * 60 * 24 * 365, samesite='Lax')
    return response


def localized_services(lang, email=None):
    result = []
    for svc in load_services():
        title = pick_localized(svc.get('title'), lang)
        description = pick_localized(svc.get('description'), lang)
        result.append({
            'id': svc['id'],
            'slug': svc['slug'],
            'title': title,
            'description': description,
            'excerpt': excerpt(description),
            'html': render_description_html(description, email=email),
        })
    return result


# ── Public routes ───────────────────────────────────────────────

@app.route('/')
def index():
    lang = resolve_lang()
    cv = load_cv_data()
    html = render_template(
        'index.html',
        cv=cv,
        lang=lang,
        t=lambda key, **kw: t(lang, key, **kw),
        recaptcha_site_key=RECAPTCHA_SITE_KEY,
        has_services=bool(load_services()),
    )
    return apply_lang_cookie(make_response(html), lang)


@app.route('/services')
def services_page():
    lang = resolve_lang()
    cv = load_cv_data()
    email = (cv or {}).get('email')
    services = localized_services(lang, email=email)
    html = render_template(
        'services.html',
        cv=cv,
        lang=lang,
        t=lambda key, **kw: t(lang, key, **kw),
        services=services,
    )
    return apply_lang_cookie(make_response(html), lang)


@app.route('/set-lang/<lang>')
def set_lang(lang):
    lang = normalize_lang(lang)
    next_url = request.args.get('next') or request.referrer or url_for('index')
    # Avoid open redirects
    if not next_url.startswith('/') or next_url.startswith('//'):
        next_url = url_for('index')
    resp = make_response(redirect(next_url))
    return apply_lang_cookie(resp, lang)


@app.route('/contact', methods=['POST'])
def contact():
    data = request.get_json(silent=True) or {}
    name    = data.get('name', '').strip()
    email   = data.get('email', '').strip()
    message = data.get('message', '').strip()
    if not name or not email or not message:
        return jsonify({'success': False, 'error': 'All fields are required.'}), 400

    # reCAPTCHA verification for contact form submissions
    recaptcha_token = data.get('recaptcha_token') or data.get('g-recaptcha-response')
    if not RECAPTCHA_SITE_KEY or not RECAPTCHA_SECRET_KEY:
        return jsonify({'success': False, 'error': 'reCAPTCHA is not configured.'}), 400
    if not recaptcha_token:
        return jsonify({'success': False, 'error': 'Please complete the reCAPTCHA.'}), 400
    try:
        resp = requests.post(
            'https://www.google.com/recaptcha/api/siteverify',
            data={
                'secret': RECAPTCHA_SECRET_KEY,
                'response': recaptcha_token,
                'remoteip': request.remote_addr,
            },
            timeout=5,
        )
        result = resp.json()
        if not result.get('success'):
            return jsonify({'success': False, 'error': 'reCAPTCHA verification failed. Please try again.'}), 400
    except Exception:
        return jsonify({'success': False, 'error': 'reCAPTCHA verification failed. Please try again.'}), 400
    recipient = os.environ.get('CONTACT_RECIPIENT_EMAIL') or app.config.get('MAIL_DEFAULT_SENDER')
    if not recipient or not app.config.get('MAIL_SERVER'):
        # Fallback: log only if mail is not configured
        print(f"[CONTACT] (mail not configured) {name} <{email}>: {message}")
        return jsonify({'success': True})

    try:
        msg = Message(
            subject=f"[diogocordeiro.pt] New message from {name}",
            recipients=[recipient],
            reply_to=email or None,
        )
        msg.body = (
            f"New contact form submission from your portfolio site:\n\n"
            f"Name: {name}\n"
            f"Email: {email}\n\n"
            f"Message:\n{message}\n"
        )
        mail.send(msg)
        return jsonify({'success': True})
    except Exception as e:
        print(f"[CONTACT][ERROR] failed to send email: {e}")
        return jsonify({'success': False, 'error': 'Unable to send email at the moment.'}), 500

# ── Admin routes ────────────────────────────────────────────────

@app.route('/admin', methods=['GET'])
def admin():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    cv = load_cv_data()
    services = load_services()
    return render_template('admin.html', cv=cv, services=services)

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    error = None
    if request.method == 'POST':
        token = request.form.get('g-recaptcha-response')
        if not RECAPTCHA_SITE_KEY or not RECAPTCHA_SECRET_KEY:
            error = 'reCAPTCHA is not configured.'
        elif not token:
            error = 'Please complete the reCAPTCHA.'
        else:
            try:
                resp = requests.post(
                    'https://www.google.com/recaptcha/api/siteverify',
                    data={
                        'secret': RECAPTCHA_SECRET_KEY,
                        'response': token,
                        'remoteip': request.remote_addr,
                    },
                    timeout=5,
                )
                result = resp.json()
                if not result.get('success'):
                    error = 'reCAPTCHA verification failed. Please try again.'
            except Exception:
                error = 'reCAPTCHA verification failed. Please try again.'

        if not error:
            if request.form.get('password') == ADMIN_PASSWORD:
                session['admin'] = True
                return redirect(url_for('admin'))
            error = 'Incorrect password.'

    return render_template('admin_login.html', error=error, recaptcha_site_key=RECAPTCHA_SITE_KEY)

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect(url_for('index'))

@app.route('/admin/upload', methods=['POST'])
def admin_upload():
    if not session.get('admin'):
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401

    if 'cv_file' not in request.files:
        return jsonify({'success': False, 'error': 'No file provided.'}), 400

    file = request.files['cv_file']
    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({'success': False, 'error': 'Please upload a .docx or .pdf file.'}), 400

    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    try:
        cv_data = parse_cv_with_cursor(filepath)
        existing = load_cv_data() or {}
        # Keep manually edited contact email unless the new CV provides one
        if existing.get('email') and not cv_data.get('email'):
            cv_data['email'] = existing['email']
        save_cv_data(cv_data)
        return jsonify({'success': True, 'data': cv_data})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/admin/cv-data')
def admin_cv_data():
    if not session.get('admin'):
        return jsonify({'error': 'Unauthorized'}), 401
    return jsonify(load_cv_data() or {})


@app.route('/admin/cv-email', methods=['PUT'])
def admin_cv_email():
    if not session.get('admin'):
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip()
    if not email or '@' not in email:
        return jsonify({'success': False, 'error': 'A valid email is required.'}), 400
    cv = load_cv_data()
    if not cv:
        return jsonify({'success': False, 'error': 'Upload a CV first before setting the email.'}), 400
    cv['email'] = email
    save_cv_data(cv)
    return jsonify({'success': True, 'email': email})


@app.route('/admin/services', methods=['GET'])
def admin_services_list():
    if not session.get('admin'):
        return jsonify({'error': 'Unauthorized'}), 401
    return jsonify({'services': load_services()})


@app.route('/admin/services', methods=['POST'])
def admin_services_create():
    if not session.get('admin'):
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    data = request.get_json(silent=True) or {}
    title = data.get('title') or {}
    description = data.get('description') or {}
    if isinstance(title, str):
        title = {'pt': title, 'en': title}
    if isinstance(description, str):
        description = {'pt': description, 'en': description}
    if not (title.get('pt') or title.get('en')):
        return jsonify({'success': False, 'error': 'Title is required (PT or EN).'}), 400
    if not (description.get('pt') or description.get('en')):
        return jsonify({'success': False, 'error': 'Description is required (PT or EN).'}), 400
    service = create_service(title, description, slug=data.get('slug'))
    return jsonify({'success': True, 'service': service})


@app.route('/admin/services/reorder', methods=['PUT'])
def admin_services_reorder():
    if not session.get('admin'):
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    data = request.get_json(silent=True) or {}
    ordered_ids = data.get('order') or data.get('ids') or []
    if not isinstance(ordered_ids, list) or not ordered_ids:
        return jsonify({'success': False, 'error': 'order must be a non-empty list of ids.'}), 400
    try:
        services = reorder_services(ordered_ids)
    except ValueError as exc:
        return jsonify({'success': False, 'error': str(exc)}), 400
    return jsonify({'success': True, 'services': services})


@app.route('/admin/services/<service_id>', methods=['PUT'])
def admin_services_update(service_id):
    if not session.get('admin'):
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    data = request.get_json(silent=True) or {}
    service = update_service(
        service_id,
        title=data.get('title'),
        description=data.get('description'),
        slug=data.get('slug'),
    )
    if not service:
        return jsonify({'success': False, 'error': 'Service not found.'}), 404
    return jsonify({'success': True, 'service': service})


@app.route('/admin/services/<service_id>', methods=['DELETE'])
def admin_services_delete(service_id):
    if not session.get('admin'):
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    if not delete_service(service_id):
        return jsonify({'success': False, 'error': 'Service not found.'}), 404
    return jsonify({'success': True})


if __name__ == '__main__':
    # Ensure default services exist on first run
    load_services()
    host = os.environ.get('HOST', '127.0.0.1')
    port = int(os.environ.get('PORT', '5000'))
    app.run(host=host, port=port, debug=True)
