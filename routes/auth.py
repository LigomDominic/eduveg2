"""
Authentication routes
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db
from models import User
from forms import LoginForm, RegisterForm
from utils import send_welcome_email

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    # Check if user is authenticated - but allow logout redirect
    # If coming from logout, don't redirect back to dashboard
    if current_user.is_authenticated and not request.args.get('logout'):
        return redirect(url_for('dashboard.index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            if user.is_active:
                from flask import session
                from datetime import datetime
                
                # Set session as permanent for timeout tracking (only for non-admins)
                if user.role != 'admin':
                    session.permanent = True
                    session['last_activity'] = datetime.now().isoformat()
                
                login_user(user, remember=True)
                next_page = request.args.get('next')
                return redirect(next_page) if next_page else redirect(url_for('dashboard.index'))
            else:
                flash('Your account has been deactivated. Please contact support.', 'error')
        else:
            flash('Invalid email or password.', 'error')
    
    return render_template('auth/login.html', form=form)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    
    form = RegisterForm()
    if form.validate_on_submit():
        # Check if user already exists
        if User.query.filter_by(email=form.email.data).first():
            flash('Email already registered. Please login instead.', 'error')
            return redirect(url_for('auth.login'))
        
        user = User(
            email=form.email.data,
            full_name=form.full_name.data,
            phone=form.phone.data,
            address=form.address.data,
            role='parent',
            is_active=True
        )
        user.set_password(form.password.data)
        
        db.session.add(user)
        db.session.commit()
        
        # Send welcome email
        try:
            send_welcome_email(user)
        except Exception as e:
            # Log error but don't fail registration
            flash('Registration successful! Please login. (Email notification could not be sent)', 'success')
        else:
            flash('Registration successful! Please check your email for a welcome message.', 'success')
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html', form=form)

@auth_bp.route('/logout')
@login_required
def logout():
    """User logout - redirects to login page"""
    from flask import session, make_response
    from flask_login import logout_user
    
    # Logout user first - this clears Flask-Login session
    logout_user()
    
    # Clear all session data
    session.clear()
    
    # Set flash message before creating response
    flash('You have been logged out successfully.', 'info')
    
    # Create response to clear cookies and redirect to login
    response = make_response(redirect(url_for('auth.login', logout='1')))
    
    # Clear remember cookie if it exists (Flask-Login uses this)
    response.set_cookie('remember_token', '', expires=0, max_age=0, path='/')
    # Clear session cookie
    response.set_cookie('session', '', expires=0, max_age=0, path='/')
    
    return response

