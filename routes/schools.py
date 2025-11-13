"""
School management routes
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from extensions import db
from models import School, User, AppSettings
from forms import SchoolForm

school_bp = Blueprint('schools', __name__)

@school_bp.route('/')
@login_required
def index():
    """List all schools"""
    if current_user.role == 'school_admin':
        # School admin sees only their school
        school = School.query.filter_by(school_admin_id=current_user.id).first()
        if school:
            return redirect(url_for('schools.view', school_id=school.id))
        else:
            flash('No school assigned to your account.', 'error')
            return redirect(url_for('dashboard.index'))
    else:
        schools = School.query.order_by(School.name).all()
        return render_template('schools/list.html', schools=schools)

@school_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """Add a new school (admin only)"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    form = SchoolForm()
    if form.validate_on_submit():
        # Check if school code already exists
        if School.query.filter_by(school_code=form.school_code.data).first():
            flash('School code already exists.', 'error')
            return render_template('schools/add.html', form=form)
        
        school = School(
            name=form.name.data,
            school_code=form.school_code.data,
            address=form.address.data,
            state=form.state.data,
            lga=form.lga.data,
            curriculum=form.curriculum.data,
            school_type=form.school_type.data,
            phone=form.phone.data,
            email=form.email.data,
            is_active=True
        )
        
        db.session.add(school)
        db.session.commit()
        
        flash('School added successfully!', 'success')
        return redirect(url_for('schools.view', school_id=school.id))
    
    return render_template('schools/add.html', form=form)

@school_bp.route('/<int:school_id>')
@login_required
def view(school_id):
    """View school details"""
    school = School.query.get_or_404(school_id)
    
    # Get school admin if assigned
    school_admin = None
    if school.school_admin_id:
        school_admin = User.query.get(school.school_admin_id)
    
    # Get available admins for assignment (admin only)
    available_admins = None
    if current_user.role == 'admin':
        available_admins = User.query.filter(User.role.in_(['parent', 'school_admin'])).order_by(User.full_name).all()
    
    return render_template('schools/view.html', 
                         school=school, 
                         school_admin=school_admin,
                         available_admins=available_admins)

@school_bp.route('/<int:school_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(school_id):
    """Edit school (admin only)"""
    school = School.query.get_or_404(school_id)
    settings = AppSettings.get_settings()

    if current_user.role == 'admin':
        pass
    elif current_user.role == 'school_admin':
        if settings and not settings.school_admin_can_manage_school:
            flash('School profile management is currently disabled for school administrators.', 'warning')
            return redirect(url_for('schools.view', school_id=school.id))
        if school.school_admin_id != current_user.id:
            flash('Access denied.', 'error')
            return redirect(url_for('dashboard.index'))
    else:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    form = SchoolForm(obj=school)
    
    if form.validate_on_submit():
        # Check if school code is being changed and if new code exists
        if form.school_code.data != school.school_code:
            if School.query.filter_by(school_code=form.school_code.data).first():
                flash('School code already exists.', 'error')
                return render_template('schools/edit.html', form=form, school=school)
        
        school.name = form.name.data
        school.school_code = form.school_code.data
        school.address = form.address.data
        school.state = form.state.data
        school.lga = form.lga.data
        school.curriculum = form.curriculum.data
        school.school_type = form.school_type.data
        school.phone = form.phone.data
        school.email = form.email.data
        
        db.session.commit()
        
        flash('School updated successfully!', 'success')
        return redirect(url_for('schools.view', school_id=school.id))
    
    return render_template('schools/edit.html', form=form, school=school)

@school_bp.route('/<int:school_id>/assign-admin', methods=['POST'])
@login_required
def assign_admin(school_id):
    """Assign school administrator (admin only)"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    school = School.query.get_or_404(school_id)
    admin_user_id = request.form.get('admin_user_id')
    
    if admin_user_id:
        admin_user = User.query.get(int(admin_user_id))
        if admin_user:
            # Update user role to school_admin if not already
            if admin_user.role != 'school_admin':
                admin_user.role = 'school_admin'
            school.school_admin_id = admin_user.id
            db.session.commit()
            flash(f'School administrator assigned: {admin_user.full_name}', 'success')
        else:
            flash('User not found.', 'error')
    else:
        # Remove school admin
        if school.school_admin_id:
            old_admin = User.query.get(school.school_admin_id)
            if old_admin and old_admin.role == 'school_admin':
                # Check if they manage other schools
                other_schools = School.query.filter_by(school_admin_id=old_admin.id).filter(School.id != school.id).count()
                if other_schools == 0:
                    old_admin.role = 'parent'  # Revert to parent if no other schools
            school.school_admin_id = None
            db.session.commit()
            flash('School administrator removed.', 'info')
    
    return redirect(url_for('schools.view', school_id=school.id))

