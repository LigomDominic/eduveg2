"""
Dashboard routes
"""
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from extensions import db
from models import User, Loan, Payment, ServiceFee, Student, School, AppSettings
from sqlalchemy import func
from datetime import datetime

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@login_required
def index():
    """Main dashboard - routes to appropriate portal based on role"""
    settings = AppSettings.get_settings()
    if current_user.role == 'admin':
        # Admin dashboard
        total_users = User.query.filter_by(role='parent').count()
        total_schools = School.query.count()
        total_loans = Loan.query.count()
        active_loans = Loan.query.filter_by(status='active').count()
        pending_loans = Loan.query.filter_by(status='pending').count()
        total_payments = db.session.query(func.sum(Payment.amount)).filter_by(status='completed').scalar() or 0
        total_service_fees = db.session.query(func.sum(ServiceFee.amount)).filter_by(status='paid').scalar() or 0
        
        # Get pending service fees for approval
        pending_service_fees = ServiceFee.query.filter_by(status='pending').order_by(ServiceFee.created_at.desc()).limit(5).all()
        pending_service_fees_count = ServiceFee.query.filter_by(status='pending').count()
        
        recent_loans = Loan.query.order_by(Loan.created_at.desc()).limit(5).all()
        recent_payments = Payment.query.order_by(Payment.created_at.desc()).limit(5).all()
        
        return render_template('dashboard/admin_dashboard.html',
                             total_users=total_users,
                             total_schools=total_schools,
                             total_loans=total_loans,
                             active_loans=active_loans,
                             pending_loans=pending_loans,
                             total_payments=float(total_payments),
                             total_service_fees=float(total_service_fees),
                             recent_loans=recent_loans,
                             recent_payments=recent_payments,
                             pending_service_fees=pending_service_fees,
                             pending_service_fees_count=pending_service_fees_count)
    elif current_user.role == 'school_admin':
        # School Admin dashboard
        school = School.query.filter_by(school_admin_id=current_user.id).first()
        if not school:
            from flask import flash, redirect, url_for
            flash('No school assigned to your account. Please contact administrator.', 'error')
            return redirect(url_for('auth.logout'))
        
        # Get students in this school
        if settings and not settings.school_admin_can_view_students:
            school_students = []
            total_students = 0
        else:
            school_students = Student.query.filter_by(school_id=school.id).all()
            total_students = len(school_students)
        
        # Get loans for students in this school
        if settings and not settings.school_admin_can_view_loans:
            school_loans = []
            total_loans = 0
            active_loans = []
            pending_loans = []
            recent_loans = []
        else:
            school_loans = Loan.query.join(Student).filter(Student.school_id == school.id).all()
            total_loans = len(school_loans)
            active_loans = [l for l in school_loans if l.status == 'active']
            pending_loans = [l for l in school_loans if l.status == 'pending']
            # Recent loan applications
            recent_loans = Loan.query.join(Student).filter(Student.school_id == school.id).order_by(Loan.created_at.desc()).limit(5).all()
        
        return render_template('dashboard/school_dashboard.html',
                             school=school,
                             total_students=total_students,
                             total_loans=total_loans,
                             active_loans=active_loans,
                             pending_loans=pending_loans,
                             recent_loans=recent_loans,
                             school_students=school_students[:10])
    else:
        # Parent/Guardian dashboard
        if settings and not settings.parent_can_view_loans:
            user_loans = []
            total_loans = 0
            active_loans = []
            completed_loans = []
            pending_loans = []
        else:
            user_loans = Loan.query.filter_by(user_id=current_user.id).all()
            total_loans = len(user_loans)
            active_loans = [l for l in user_loans if l.status == 'active']
            completed_loans = [l for l in user_loans if l.status == 'completed']
            pending_loans = [l for l in user_loans if l.status == 'pending']
        
        # Check service fee payment
        approved_service_fee = ServiceFee.query.filter_by(user_id=current_user.id, status='paid').first()
        has_paid_service_fee = approved_service_fee is not None
        
        # Get all service fees for tracking
        all_service_fees = ServiceFee.query.filter_by(user_id=current_user.id).order_by(ServiceFee.created_at.desc()).all()
        pending_service_fee = ServiceFee.query.filter_by(user_id=current_user.id, status='pending').first()
        
        # Calculate total amount paid
        total_paid = sum(float(l.amount_paid) for l in user_loans)
        total_balance = sum(float(l.balance) for l in active_loans)
        
        # Get students
        if settings and not settings.parent_can_manage_students:
            students = []
        else:
            students = Student.query.filter_by(parent_id=current_user.id).all()
        
        # Upcoming payments
        upcoming_payments = []
        for loan in active_loans:
            if loan.next_payment_due:
                upcoming_payments.append({
                    'loan': loan,
                    'due_date': loan.next_payment_due,
                    'amount': loan.installment_amount
                })
        upcoming_payments.sort(key=lambda x: x['due_date'])
        
        return render_template('dashboard/parent_dashboard.html',
                             total_loans=total_loans,
                             active_loans=active_loans,
                             completed_loans=completed_loans,
                             pending_loans=pending_loans,
                             has_paid_service_fee=has_paid_service_fee,
                             approved_service_fee=approved_service_fee,
                             pending_service_fee=pending_service_fee,
                             all_service_fees=all_service_fees,
                             total_paid=total_paid,
                             total_balance=total_balance,
                             students=students,
                             upcoming_payments=upcoming_payments[:5])

