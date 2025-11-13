"""
Loan management routes
"""
import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from extensions import db
from models import Loan, Student, School, ServiceFee, AppSettings
from forms import LoanApplicationForm
from utils import generate_loan_number, calculate_installment_amount, calculate_due_date, IDENTIFICATION_TYPE_LABELS, send_loan_approval_email
from datetime import datetime

loan_bp = Blueprint('loans', __name__)


def save_uploaded_file(file_storage, filename_prefix):
    """Save an uploaded file to the loan docs directory and return relative static path."""
    if not file_storage or not getattr(file_storage, 'filename', ''):
        return None
    filename = secure_filename(file_storage.filename)
    if not filename:
        return None
    _, ext = os.path.splitext(filename)
    timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S%f')
    final_filename = f"{filename_prefix}_{timestamp}{ext.lower()}"
    upload_root = os.path.join(current_app.config['UPLOAD_FOLDER'], 'loan_docs')
    os.makedirs(upload_root, exist_ok=True)
    file_path = os.path.join(upload_root, final_filename)
    file_storage.save(file_path)
    return os.path.join('uploads', 'loan_docs', final_filename).replace('\\', '/')


@loan_bp.route('/')
@login_required
def index():
    """List all loans"""
    settings = AppSettings.get_settings()
    if current_user.role == 'admin':
        loans = Loan.query.order_by(Loan.created_at.desc()).all()
    elif current_user.role == 'school_admin':
        if settings and not settings.school_admin_can_view_loans:
            flash('Loans access is currently disabled for school administrators.', 'warning')
            return redirect(url_for('dashboard.index'))
        school = School.query.filter_by(school_admin_id=current_user.id).first()
        if not school:
            flash('No school assigned to your account. Please contact the administrator.', 'error')
            return redirect(url_for('dashboard.index'))
        loans = (Loan.query.join(Student)
                 .filter(Student.school_id == school.id)
                 .order_by(Loan.created_at.desc())
                 .all())
    else:
        if settings and not settings.parent_can_view_loans:
            flash('Loans access is currently disabled. Please contact support for more information.', 'warning')
            return redirect(url_for('dashboard.index'))
        loans = Loan.query.filter_by(user_id=current_user.id).order_by(Loan.created_at.desc()).all()
    
    return render_template('loans/list.html', loans=loans)

@loan_bp.route('/apply', methods=['GET', 'POST'])
@login_required
def apply():
    """Apply for a loan"""
    settings = AppSettings.get_settings()
    installment_months = 3
    if current_user.role != 'parent':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    if settings and not settings.parent_can_apply_loans:
        flash('Loan applications are currently disabled by the administrator.', 'warning')
        return redirect(url_for('loans.index'))
    if settings and not settings.parent_can_view_loans:
        flash('Loan access is currently disabled. Please contact support.', 'warning')
        return redirect(url_for('dashboard.index'))
    # Check if user has paid service fee
    service_fee = ServiceFee.query.filter_by(user_id=current_user.id, status='paid').first()
    if not service_fee:
        flash('You must pay the service fee before applying for a loan.', 'error')
        return redirect(url_for('payments.pay_service_fee'))
    
    form = LoanApplicationForm()
    default_interest_rate = settings.default_interest_rate or 0
    if not form.interest_rate.render_kw:
        form.interest_rate.render_kw = {}
    form.interest_rate.render_kw.update({'readonly': True, 'type': 'hidden'})
    form.interest_rate.data = default_interest_rate
    form.installment_count.data = installment_months
    # Populate student choices
    students = Student.query.filter_by(parent_id=current_user.id).all()
    form.student_id.choices = [(s.id, f"{s.full_name} - {s.school.name}") for s in students]
    
    if not students:
        if settings and not settings.parent_can_manage_students:
            flash('Student management is currently disabled. Please contact support to update student information.', 'warning')
            return redirect(url_for('dashboard.index'))
        flash('Please add a student first before applying for a loan.', 'error')
        return redirect(url_for('students.add'))
    
    if form.validate_on_submit():
        student = Student.query.get_or_404(form.student_id.data)
        
        # Calculate installment amount and total
        installment_amount, total_amount = calculate_installment_amount(
            form.loan_amount.data,
            default_interest_rate,
            installment_months
        )
        
        # Calculate due date
        due_date = calculate_due_date(datetime.now(), installment_months)

        borrower_id_doc_path = save_uploaded_file(form.identification_document.data, 'borrower_id')
        passport_photo_path = save_uploaded_file(form.passport_photo.data, 'passport_photo')
        guarantor_id_doc_path = save_uploaded_file(form.guarantor_identification_document.data, 'guarantor_id')
        if not all([borrower_id_doc_path, passport_photo_path, guarantor_id_doc_path]):
            flash('File upload failed. Please check your documents and try again.', 'error')
            form.interest_rate.data = default_interest_rate
            form.installment_count.data = installment_months
            return render_template('loans/apply.html', form=form, default_interest_rate=float(default_interest_rate), installment_months=installment_months)
        
        loan = Loan(
            loan_number=generate_loan_number(),
            user_id=current_user.id,
            student_id=student.id,
            school_id=student.school_id,
            loan_amount=form.loan_amount.data,
            interest_rate=default_interest_rate,
            total_amount=total_amount,
            installment_count=installment_months,
            installment_amount=installment_amount,
            status='pending',
            application_date=datetime.now(),
            due_date=due_date,
            borrower_identification_type=form.identification_type.data,
            borrower_identification_number=form.identification_number.data.strip(),
            borrower_identification_document=borrower_id_doc_path,
            borrower_passport_photo=passport_photo_path,
            guarantor_name=form.guarantor_name.data.strip(),
            guarantor_address=form.guarantor_address.data.strip(),
            guarantor_identification_type=form.guarantor_identification_type.data,
            guarantor_identification_number=form.guarantor_identification_number.data.strip(),
            guarantor_identification_document=guarantor_id_doc_path
        )
        
        db.session.add(loan)
        db.session.commit()
        
        flash('Loan application submitted successfully!', 'success')
        return redirect(url_for('loans.view', loan_id=loan.id))
    
    form.interest_rate.data = default_interest_rate
    form.installment_count.data = installment_months
    return render_template('loans/apply.html', form=form, default_interest_rate=float(default_interest_rate), installment_months=installment_months)

@loan_bp.route('/<int:loan_id>')
@login_required
def view(loan_id):
    """View loan details"""
    settings = AppSettings.get_settings()
    if current_user.role == 'admin':
        loan = Loan.query.get_or_404(loan_id)
    elif current_user.role == 'school_admin':
        if settings and not settings.school_admin_can_view_loans:
            flash('Loans access is currently disabled for school administrators.', 'warning')
            return redirect(url_for('dashboard.index'))
        school = School.query.filter_by(school_admin_id=current_user.id).first()
        if not school:
            flash('No school assigned to your account. Please contact the administrator.', 'error')
            return redirect(url_for('dashboard.index'))
        loan = (Loan.query.join(Student)
                .filter(Loan.id == loan_id, Student.school_id == school.id)
                .first_or_404())
    else:
        if settings and not settings.parent_can_view_loans:
            flash('Loans access is currently disabled. Please contact support for more information.', 'warning')
            return redirect(url_for('dashboard.index'))
        loan = Loan.query.filter_by(id=loan_id, user_id=current_user.id).first_or_404()
    
    return render_template('loans/view.html', loan=loan, identification_labels=IDENTIFICATION_TYPE_LABELS)

@loan_bp.route('/<int:loan_id>/approve', methods=['POST'])
@login_required
def approve(loan_id):
    """Approve a loan (admin only)"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    loan = Loan.query.get_or_404(loan_id)
    if loan.status != 'pending':
        flash('Loan cannot be approved in its current status.', 'error')
        return redirect(url_for('loans.view', loan_id=loan_id))
    
    loan.status = 'approved'
    loan.approval_date = datetime.now()
    db.session.commit()
    
    # Send loan approval email
    try:
        send_loan_approval_email(loan.user, loan)
    except Exception as e:
        # Log error but don't fail approval
        current_app.logger.error(f'Failed to send loan approval email: {str(e)}')
    
    flash('Loan approved successfully!', 'success')
    return redirect(url_for('loans.view', loan_id=loan_id))

@loan_bp.route('/<int:loan_id>/disburse', methods=['POST'])
@login_required
def disburse(loan_id):
    """Disburse a loan (admin only)"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    loan = Loan.query.get_or_404(loan_id)
    if loan.status != 'approved':
        flash('Loan must be approved before disbursement.', 'error')
        return redirect(url_for('loans.view', loan_id=loan_id))
    
    loan.status = 'active'
    loan.disbursement_date = datetime.now()
    db.session.commit()
    
    flash('Loan disbursed successfully!', 'success')
    return redirect(url_for('loans.view', loan_id=loan_id))

@loan_bp.route('/<int:loan_id>/reject', methods=['POST'])
@login_required
def reject(loan_id):
    """Reject a loan (admin only)"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    loan = Loan.query.get_or_404(loan_id)
    if loan.status != 'pending':
        flash('Loan cannot be rejected in its current status.', 'error')
        return redirect(url_for('loans.view', loan_id=loan_id))
    
    loan.status = 'rejected'
    db.session.commit()
    
    flash('Loan rejected.', 'info')
    return redirect(url_for('loans.view', loan_id=loan_id))

