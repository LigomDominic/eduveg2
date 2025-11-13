"""
EduVeg - School Fee Lending Platform
A platform for managing school fee loans and installment payments in Nigeria
"""

from flask import Flask, redirect, url_for, render_template, request, g
from flask_wtf.csrf import CSRFProtect, generate_csrf
from flask_login import current_user
from werkzeug.security import generate_password_hash
import os
from datetime import datetime
from sqlalchemy.exc import OperationalError

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
# Use instance folder for database (Flask default)
instance_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance')
os.makedirs(instance_path, exist_ok=True)
db_path = os.path.join(instance_path, 'eduveg.db')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', f'sqlite:///{db_path}')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['WTF_CSRF_ENABLED'] = True
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')

# Session Configuration
app.config['PERMANENT_SESSION_LIFETIME'] = 1800  # 30 minutes in seconds (for client-side timeout)
app.config['SESSION_COOKIE_SECURE'] = os.environ.get('FLASK_ENV') == 'production'  # HTTPS only in production
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# Flutterwave Configuration
app.config['FLUTTERWAVE_PUBLIC_KEY'] = os.environ.get('FLUTTERWAVE_PUBLIC_KEY', '')
app.config['FLUTTERWAVE_SECRET_KEY'] = os.environ.get('FLUTTERWAVE_SECRET_KEY', '')
app.config['FLUTTERWAVE_ENCRYPTION_KEY'] = os.environ.get('FLUTTERWAVE_ENCRYPTION_KEY', '')
app.config['FLUTTERWAVE_ENVIRONMENT'] = os.environ.get('FLUTTERWAVE_ENVIRONMENT', 'sandbox')  # sandbox or live

# Email Configuration
app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.environ.get('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', '1', 'yes']
app.config['MAIL_USE_SSL'] = os.environ.get('MAIL_USE_SSL', 'false').lower() in ['true', '1', 'yes']
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME', '')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD', '')
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@eduveg.com')
app.config['MAIL_SUPPRESS_SEND'] = os.environ.get('MAIL_SUPPRESS_SEND', 'false').lower() in ['true', '1', 'yes']

# Initialize CSRF protection
csrf = CSRFProtect(app)

# Make csrf_token available in all templates
@app.context_processor
def inject_csrf_token():
    return dict(csrf_token=lambda: generate_csrf())

# Initialize extensions
from extensions import db, login_manager, mail
db.init_app(app)
login_manager.init_app(app)
mail.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'

# Import models (must be after db initialization)
from models import User, School, Student, Loan, Payment, ServiceFee, AppSettings

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    return render_template('landing.html')

# Register blueprints
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.loans import loan_bp
from routes.payments import payment_bp
from routes.schools import school_bp
from routes.students import student_bp
from routes.profile import profile_bp
from routes.reports import reports_bp
from routes.class_levels import class_levels_bp
from routes.settings import settings_bp

app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(dashboard_bp, url_prefix='/dashboard')
app.register_blueprint(loan_bp, url_prefix='/loans')
app.register_blueprint(payment_bp, url_prefix='/payments')
app.register_blueprint(school_bp, url_prefix='/schools')
app.register_blueprint(student_bp, url_prefix='/students')
app.register_blueprint(profile_bp, url_prefix='/profile')
app.register_blueprint(reports_bp, url_prefix='/reports')
app.register_blueprint(class_levels_bp, url_prefix='/class-levels')
app.register_blueprint(settings_bp, url_prefix='/settings')

# Import and register search blueprint
from routes.search import search_bp
app.register_blueprint(search_bp, url_prefix='/search')


def load_app_settings():
    """Retrieve application settings with request-level caching."""
    if hasattr(g, '_app_settings'):
        return g._app_settings
    try:
        settings = AppSettings.get_settings()
    except OperationalError:
        db.create_all()
        try:
            settings = AppSettings.get_settings()
        except Exception:
            db.session.rollback()
            settings = None
    except Exception:
        db.session.rollback()
        settings = None
    g._app_settings = settings
    return settings


@app.before_request
def check_session_timeout():
    """Check and enforce session timeout for non-admin users."""
    # Skip for static files, login, register, logout, and landing page
    if (request.path.startswith('/static') or 
        request.path in ['/login', '/register', '/logout', '/'] or
        request.endpoint == 'auth.login' or
        request.endpoint == 'auth.register' or
        request.endpoint == 'auth.logout' or
        request.endpoint == 'index'):
        return
    
    # Only check timeout for authenticated non-admin users
    if current_user.is_authenticated and current_user.role != 'admin':
        # Make session permanent for timeout tracking
        from flask import session
        from datetime import datetime, timedelta
        
        # Set session as permanent
        session.permanent = True
        
        # Check if session has expired (30 minutes for clients)
        if 'last_activity' in session:
            last_activity = datetime.fromisoformat(session['last_activity'])
            timeout_duration = timedelta(seconds=app.config['PERMANENT_SESSION_LIFETIME'])
            
            if datetime.now() - last_activity > timeout_duration:
                # Session expired - logout user
                from flask_login import logout_user
                logout_user()
                from flask import flash
                flash('Your session has expired due to inactivity. Please login again.', 'warning')
                return redirect(url_for('auth.login'))
        
        # Update last activity timestamp
        session['last_activity'] = datetime.now().isoformat()

@app.before_request
def enforce_maintenance_mode():
    """Prevent non-admin users from accessing the platform during maintenance."""
    if request.path.startswith('/static'):
        return

    settings = load_app_settings()
    if not settings or not settings.maintenance_mode:
        return

    allowed_endpoints = {'auth.login', 'auth.logout'}
    if current_user.is_authenticated and current_user.role == 'admin':
        return
    if request.endpoint in allowed_endpoints:
        return

    return render_template('maintenance.html'), 503


@app.context_processor
def inject_app_settings():
    """Expose application settings to all templates."""
    settings = load_app_settings()
    # Add Flutterwave public key to settings for templates
    if settings:
        settings.flutterwave_public_key = app.config.get('FLUTTERWAVE_PUBLIC_KEY', '')
    return {'app_settings': settings}

def create_admin_user():
    """Create admin user if it doesn't exist"""
    with app.app_context():
        db.create_all()
        
        if not User.query.filter_by(email='admin@eduveg.com').first():
            admin = User(
                email='admin@eduveg.com',
                full_name='System Administrator',
                phone='+2348000000000',
                role='admin',
                is_active=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("Admin user created: admin@eduveg.com / admin123")

if __name__ == '__main__':
    create_admin_user()
    app.run(debug=True, host='0.0.0.0', port=5000)

