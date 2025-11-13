"""
Student management routes
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from extensions import db
from models import Student, School, AppSettings, ClassLevel
from forms import StudentForm

student_bp = Blueprint('students', __name__)

@student_bp.route('/')
@login_required
def index():
    """List all students"""
    settings = AppSettings.get_settings()
    if current_user.role == 'admin':
        students = Student.query.order_by(Student.created_at.desc()).all()
    elif current_user.role == 'school_admin':
        if settings and not settings.school_admin_can_view_students:
            flash('Student access is currently disabled for school administrators.', 'warning')
            return redirect(url_for('dashboard.index'))
        school = School.query.filter_by(school_admin_id=current_user.id).first()
        if not school:
            flash('No school assigned to your account. Please contact the administrator.', 'error')
            return redirect(url_for('dashboard.index'))
        students = Student.query.filter_by(school_id=school.id).order_by(Student.created_at.desc()).all()
    else:
        if settings and not settings.parent_can_manage_students:
            flash('Student management is currently disabled. Please contact support for assistance.', 'warning')
            return redirect(url_for('dashboard.index'))
        students = Student.query.filter_by(parent_id=current_user.id).order_by(Student.created_at.desc()).all()
    
    return render_template('students/list.html', students=students)

@student_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    """Add a new student"""
    settings = AppSettings.get_settings()
    if current_user.role != 'parent':
        flash('Access denied.', 'error')
        return redirect(url_for('students.index'))
    if settings and not settings.parent_can_manage_students:
        flash('Student management is currently disabled. Please contact support.', 'warning')
        return redirect(url_for('students.index'))

    form = StudentForm()
    
    # Populate school choices
    schools = School.query.filter_by(is_active=True).order_by(School.name).all()
    form.school_id.choices = [(s.id, s.name) for s in schools]
    
    if not schools:
        flash('No schools available. Please contact admin.', 'error')
        return redirect(url_for('dashboard.index'))

    class_levels = ClassLevel.query.filter_by(is_active=True).order_by(ClassLevel.display_order, ClassLevel.name).all()
    if not class_levels:
        flash('No class levels are configured yet. Please contact the administrator.', 'error')
        return redirect(url_for('students.index'))
    form.class_level.choices = [(cl.name, cl.name) for cl in class_levels]
    
    if form.validate_on_submit():
        student = Student(
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            middle_name=form.middle_name.data,
            date_of_birth=form.date_of_birth.data,
            admission_number=form.admission_number.data,
            class_level=form.class_level.data,
            academic_session=form.academic_session.data,
            parent_id=current_user.id,
            school_id=form.school_id.data
        )
        
        db.session.add(student)
        db.session.commit()
        
        flash('Student added successfully!', 'success')
        return redirect(url_for('students.view', student_id=student.id))
    
    return render_template('students/add.html', form=form)

@student_bp.route('/<int:student_id>')
@login_required
def view(student_id):
    """View student details"""
    settings = AppSettings.get_settings()
    if current_user.role == 'admin':
        student = Student.query.get_or_404(student_id)
    elif current_user.role == 'school_admin':
        if settings and not settings.school_admin_can_view_students:
            flash('Student access is currently disabled for school administrators.', 'warning')
            return redirect(url_for('dashboard.index'))
        school = School.query.filter_by(school_admin_id=current_user.id).first()
        if not school:
            flash('No school assigned to your account. Please contact the administrator.', 'error')
            return redirect(url_for('dashboard.index'))
        student = Student.query.filter_by(id=student_id, school_id=school.id).first_or_404()
    else:
        if settings and not settings.parent_can_manage_students:
            flash('Student management is currently disabled. Please contact support.', 'warning')
            return redirect(url_for('dashboard.index'))
        student = Student.query.filter_by(id=student_id, parent_id=current_user.id).first_or_404()
    
    return render_template('students/view.html', student=student)

@student_bp.route('/<int:student_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(student_id):
    """Edit student"""
    settings = AppSettings.get_settings()
    if current_user.role == 'admin':
        student = Student.query.get_or_404(student_id)
    elif current_user.role == 'parent':
        if settings and not settings.parent_can_manage_students:
            flash('Student management is currently disabled. Please contact support.', 'warning')
            return redirect(url_for('dashboard.index'))
        student = Student.query.filter_by(id=student_id, parent_id=current_user.id).first_or_404()
    else:
        flash('Access denied.', 'error')
        return redirect(url_for('students.index'))
    
    form = StudentForm(obj=student)
    
    # Populate school choices
    schools = School.query.filter_by(is_active=True).order_by(School.name).all()
    form.school_id.choices = [(s.id, s.name) for s in schools]

    class_levels = ClassLevel.query.filter_by(is_active=True).order_by(ClassLevel.display_order, ClassLevel.name).all()
    if not class_levels:
        flash('No class levels are configured yet. Please contact the administrator.', 'error')
        return redirect(url_for('students.index'))
    form.class_level.choices = [(cl.name, cl.name) for cl in class_levels]
    if request.method == 'GET':
        form.class_level.data = student.class_level
    
    if form.validate_on_submit():
        student.first_name = form.first_name.data
        student.last_name = form.last_name.data
        student.middle_name = form.middle_name.data
        student.date_of_birth = form.date_of_birth.data
        student.admission_number = form.admission_number.data
        student.class_level = form.class_level.data
        student.academic_session = form.academic_session.data
        student.school_id = form.school_id.data
        
        db.session.commit()
        
        flash('Student updated successfully!', 'success')
        return redirect(url_for('students.view', student_id=student.id))
    
    return render_template('students/edit.html', form=form, student=student)

@student_bp.route('/<int:student_id>/delete', methods=['POST'])
@login_required
def delete(student_id):
    """Delete student"""
    settings = AppSettings.get_settings()
    if current_user.role == 'admin':
        student = Student.query.get_or_404(student_id)
    elif current_user.role == 'parent':
        if settings and not settings.parent_can_manage_students:
            flash('Student management is currently disabled. Please contact support.', 'warning')
            return redirect(url_for('dashboard.index'))
        student = Student.query.filter_by(id=student_id, parent_id=current_user.id).first_or_404()
    else:
        flash('Access denied.', 'error')
        return redirect(url_for('students.index'))
    
    # Check if student has active loans
    if student.loans and any(loan.status == 'active' for loan in student.loans):
        flash('Cannot delete student with active loans.', 'error')
        return redirect(url_for('students.view', student_id=student_id))
    
    db.session.delete(student)
    db.session.commit()
    
    flash('Student deleted successfully!', 'success')
    return redirect(url_for('students.index'))

