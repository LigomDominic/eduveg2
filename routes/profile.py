"""
Profile management routes
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from extensions import db
from models import User
from forms import UserUpdateForm, ChangePasswordForm
from sqlalchemy import or_
import os
from datetime import datetime

profile_bp = Blueprint('profile', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_profile_picture(file, user_id):
    """Save profile picture and return filename"""
    if file and allowed_file(file.filename):
        # Generate unique filename
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f'profile_{user_id}_{timestamp}.{ext}'
        
        # Create uploads directory if it doesn't exist
        upload_folder = os.path.join(current_app.root_path, 'static', 'uploads', 'profiles')
        os.makedirs(upload_folder, exist_ok=True)
        
        # Save file
        filepath = os.path.join(upload_folder, filename)
        file.save(filepath)
        
        # Return relative path for database
        return f'uploads/profiles/{filename}'
    return None

def delete_profile_picture(filename):
    """Delete profile picture file"""
    if filename:
        filepath = os.path.join(current_app.root_path, 'static', filename)
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception as e:
                print(f"Error deleting profile picture: {e}")

@profile_bp.route('/')
@login_required
def index():
    """View own profile"""
    return redirect(url_for('profile.view', user_id=current_user.id))

@profile_bp.route('/<int:user_id>')
@login_required
def view(user_id):
    """View user profile"""
    user = User.query.get_or_404(user_id)
    
    # Check permissions
    if current_user.role != 'admin' and current_user.id != user_id:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    return render_template('profile/view.html', user=user)

@profile_bp.route('/<int:user_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(user_id):
    """Edit user profile"""
    user = User.query.get_or_404(user_id)
    
    # Check permissions
    if current_user.role != 'admin' and current_user.id != user_id:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    form = UserUpdateForm(obj=user)
    
    if form.validate_on_submit():
        # Check if email is being changed and if it's already taken
        if form.email.data != user.email:
            existing_user = User.query.filter_by(email=form.email.data).first()
            if existing_user and existing_user.id != user.id:
                flash('Email already exists. Please use a different email.', 'error')
                return render_template('profile/edit.html', form=form, user=user)
        
        # Update user fields
        user.full_name = form.full_name.data
        user.email = form.email.data
        user.phone = form.phone.data
        user.address = form.address.data
        user.state = form.state.data if form.state.data else None
        user.lga = form.lga.data if form.lga.data else None
        user.city = form.city.data if form.city.data else None
        user.postal_code = form.postal_code.data if form.postal_code.data else None
        user.date_of_birth = form.date_of_birth.data if form.date_of_birth.data else None
        user.gender = form.gender.data if form.gender.data else None
        user.bio = form.bio.data if form.bio.data else None
        
        # Handle profile picture upload
        if form.profile_picture.data:
            # Delete old profile picture if exists
            if user.profile_picture:
                delete_profile_picture(user.profile_picture)
            
            # Save new profile picture
            filename = save_profile_picture(form.profile_picture.data, user.id)
            if filename:
                user.profile_picture = filename
        
        db.session.commit()
        
        if current_user.role == 'admin' and current_user.id != user.id:
            flash(f'Profile updated successfully for {user.full_name}!', 'success')
        else:
            flash('Profile updated successfully!', 'success')
        
        return redirect(url_for('profile.view', user_id=user.id))
    
    return render_template('profile/edit.html', form=form, user=user)

@profile_bp.route('/<int:user_id>/change-password', methods=['GET', 'POST'])
@login_required
def change_password(user_id):
    """Change user password"""
    user = User.query.get_or_404(user_id)
    
    # Check permissions - users can only change their own password, admins can change any
    if current_user.role != 'admin' and current_user.id != user_id:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    form = ChangePasswordForm()
    
    if form.validate_on_submit():
        # Verify current password (for non-admin users or when admin changes their own password)
        if (current_user.role != 'admin' or current_user.id == user.id) and form.current_password.data:
            if not user.check_password(form.current_password.data):
                flash('Current password is incorrect.', 'error')
                return render_template('profile/change_password.html', form=form, user=user)
        
        # Set new password
        user.set_password(form.new_password.data)
        db.session.commit()
        
        if current_user.role == 'admin' and current_user.id != user.id:
            flash(f'Password changed successfully for {user.full_name}!', 'success')
        else:
            flash('Password changed successfully!', 'success')
        
        return redirect(url_for('profile.view', user_id=user.id))
    
    return render_template('profile/change_password.html', form=form, user=user)

@profile_bp.route('/<int:user_id>/delete-picture', methods=['POST'])
@login_required
def delete_picture(user_id):
    """Delete profile picture"""
    user = User.query.get_or_404(user_id)
    
    # Check permissions
    if current_user.role != 'admin' and current_user.id != user_id:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    if user.profile_picture:
        delete_profile_picture(user.profile_picture)
        user.profile_picture = None
        db.session.commit()
        flash('Profile picture deleted successfully!', 'success')
    else:
        flash('No profile picture to delete.', 'info')
    
    return redirect(url_for('profile.view', user_id=user.id))

@profile_bp.route('/users')
@login_required
def list_users():
    """List all users (admin only)"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    # Get filter parameters
    role_filter = request.args.get('role', 'all')
    status_filter = request.args.get('status', 'all')
    search_query = request.args.get('search', '')
    
    # Build query
    query = User.query
    
    if role_filter != 'all':
        query = query.filter_by(role=role_filter)
    
    if status_filter == 'active':
        query = query.filter_by(is_active=True)
    elif status_filter == 'inactive':
        query = query.filter_by(is_active=False)
    
    if search_query:
        query = query.filter(
            or_(
                User.full_name.ilike(f'%{search_query}%'),
                User.email.ilike(f'%{search_query}%'),
                User.phone.ilike(f'%{search_query}%')
            )
        )
    
    users = query.order_by(User.created_at.desc()).all()
    
    # Get counts
    total_users = User.query.count()
    parent_count = User.query.filter_by(role='parent').count()
    admin_count = User.query.filter_by(role='admin').count()
    school_admin_count = User.query.filter_by(role='school_admin').count()
    active_count = User.query.filter_by(is_active=True).count()
    inactive_count = User.query.filter_by(is_active=False).count()
    
    return render_template('profile/users_list.html',
                         users=users,
                         role_filter=role_filter,
                         status_filter=status_filter,
                         search_query=search_query,
                         total_users=total_users,
                         parent_count=parent_count,
                         admin_count=admin_count,
                         school_admin_count=school_admin_count,
                         active_count=active_count,
                         inactive_count=inactive_count)

