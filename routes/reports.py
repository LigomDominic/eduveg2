"""
Reports and print management routes
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import login_required, current_user
from flask_mail import Message
from extensions import db, mail
from models import User, School, Student, Loan, Payment, ServiceFee, AppSettings
from forms import SendReportForm
from sqlalchemy import func
from datetime import datetime
from threading import Thread
import sys
import os

# Import report generator utilities
# Add parent directory to path for imports
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

# Import from utils directory
import importlib.util
spec = importlib.util.spec_from_file_location("report_generator", os.path.join(parent_dir, "utils", "report_generator.py"))
report_generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report_generator)
generate_pdf_report = report_generator.generate_pdf_report
generate_csv_report = report_generator.generate_csv_report

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/')
@login_required
def index():
    """Reports dashboard"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    return render_template('reports/index.html')

@reports_bp.route('/payments')
@login_required
def payments_report():
    """Payments report - print view"""
    if current_user.role == 'admin':
        payments = Payment.query.order_by(Payment.created_at.desc()).all()
    else:
        user_loans = Loan.query.filter_by(user_id=current_user.id).all()
        loan_ids = [loan.id for loan in user_loans]
        payments = Payment.query.filter(Payment.loan_id.in_(loan_ids)).order_by(Payment.created_at.desc()).all()
    
    total_amount = sum(float(p.amount) for p in payments if p.status == 'completed')
    
    return render_template('reports/payments_report.html', 
                         payments=payments, 
                         total_amount=total_amount,
                         is_print=True)

@reports_bp.route('/schools')
@login_required
def schools_report():
    """Schools report - print view"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    schools = School.query.order_by(School.name).all()
    total_schools = len(schools)
    active_schools = len([s for s in schools if s.is_active])
    
    return render_template('reports/schools_report.html',
                         schools=schools,
                         total_schools=total_schools,
                         active_schools=active_schools,
                         is_print=True)

@reports_bp.route('/students')
@login_required
def students_report():
    """Students report - print view"""
    if current_user.role == 'admin':
        students = Student.query.order_by(Student.created_at.desc()).all()
    else:
        students = Student.query.filter_by(parent_id=current_user.id).order_by(Student.created_at.desc()).all()
    
    total_students = len(students)
    
    return render_template('reports/students_report.html',
                         students=students,
                         total_students=total_students,
                         is_print=True)

@reports_bp.route('/parents')
@login_required
def parents_report():
    """Parents/Users report - print view"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    parents = User.query.filter_by(role='parent').order_by(User.created_at.desc()).all()
    total_parents = len(parents)
    active_parents = len([p for p in parents if p.is_active])
    
    return render_template('reports/parents_report.html',
                         parents=parents,
                         total_parents=total_parents,
                         active_parents=active_parents,
                         is_print=True)

@reports_bp.route('/loans')
@login_required
def loans_report():
    """Loans report - print view"""
    if current_user.role == 'admin':
        loans = Loan.query.order_by(Loan.created_at.desc()).all()
    else:
        loans = Loan.query.filter_by(user_id=current_user.id).order_by(Loan.created_at.desc()).all()
    
    total_loans = len(loans)
    total_amount = sum(float(l.loan_amount) for l in loans)
    active_loans = len([l for l in loans if l.status == 'active'])
    
    return render_template('reports/loans_report.html',
                         loans=loans,
                         total_loans=total_loans,
                         total_amount=total_amount,
                         active_loans=active_loans,
                         is_print=True)

@reports_bp.route('/service-fees')
@login_required
def service_fees_report():
    """Service fees report - print view"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    service_fees = ServiceFee.query.order_by(ServiceFee.created_at.desc()).all()
    total_fees = len(service_fees)
    total_amount = sum(float(f.amount) for f in service_fees if f.status == 'paid')
    pending_count = len([f for f in service_fees if f.status == 'pending'])
    
    return render_template('reports/service_fees_report.html',
                         service_fees=service_fees,
                         total_fees=total_fees,
                         total_amount=total_amount,
                         pending_count=pending_count,
                         is_print=True)


def get_report_data(report_type):
    """Get data for a specific report type"""
    if report_type == 'payments':
        if current_user.role == 'admin':
            payments = Payment.query.order_by(Payment.created_at.desc()).all()
        else:
            user_loans = Loan.query.filter_by(user_id=current_user.id).all()
            loan_ids = [loan.id for loan in user_loans]
            payments = Payment.query.filter(Payment.loan_id.in_(loan_ids)).order_by(Payment.created_at.desc()).all()
        total_amount = sum(float(p.amount) for p in payments if p.status == 'completed')
        return {'payments': payments, 'total_amount': total_amount}
    
    elif report_type == 'schools':
        schools = School.query.order_by(School.name).all()
        return {'schools': schools}
    
    elif report_type == 'students':
        if current_user.role == 'admin':
            students = Student.query.order_by(Student.created_at.desc()).all()
        else:
            students = Student.query.filter_by(parent_id=current_user.id).order_by(Student.created_at.desc()).all()
        return {'students': students}
    
    elif report_type == 'parents':
        parents = User.query.filter_by(role='parent').order_by(User.created_at.desc()).all()
        return {'parents': parents}
    
    elif report_type == 'loans':
        if current_user.role == 'admin':
            loans = Loan.query.order_by(Loan.created_at.desc()).all()
        else:
            loans = Loan.query.filter_by(user_id=current_user.id).order_by(Loan.created_at.desc()).all()
        return {'loans': loans}
    
    elif report_type == 'service_fees':
        service_fees = ServiceFee.query.order_by(ServiceFee.created_at.desc()).all()
        total_amount = sum(float(f.amount) for f in service_fees if f.status == 'paid')
        return {'service_fees': service_fees, 'total_amount': total_amount}
    
    return {}


def send_report_email_async(app, msg):
    """Send email asynchronously"""
    with app.app_context():
        try:
            mail.send(msg)
        except Exception as e:
            current_app.logger.error(f'Failed to send report email: {str(e)}')


@reports_bp.route('/send', methods=['GET', 'POST'])
@login_required
def send_report():
    """Send report via email"""
    if current_user.role != 'admin':
        flash('Access denied. Administrators only.', 'error')
        return redirect(url_for('dashboard.index'))
    
    form = SendReportForm()
    
    if form.validate_on_submit():
        try:
            # Get report data
            report_type = form.report_type.data
            report_format = form.format.data
            recipient_email = form.recipient_email.data
            custom_subject = form.subject.data
            custom_message = form.message.data
            
            # Get report data
            data = get_report_data(report_type)
            
            # Generate report file
            report_titles = {
                'payments': 'Payments Report',
                'schools': 'Schools Report',
                'students': 'Students Report',
                'parents': 'Parents/Users Report',
                'loans': 'Loans Report',
                'service_fees': 'Service Fees Report'
            }
            
            title = report_titles.get(report_type, 'Report')
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            if report_format == 'pdf':
                file_buffer = generate_pdf_report(report_type, data, title)
                filename = f"{report_type}_report_{timestamp}.pdf"
                content_type = 'application/pdf'
            else:  # csv
                file_buffer = generate_csv_report(report_type, data)
                filename = f"{report_type}_report_{timestamp}.csv"
                content_type = 'text/csv'
            
            # Get email settings
            settings = AppSettings.get_settings()
            from_name = settings.email_from_name or 'EduVeg'
            from_address = settings.email_from_address or current_app.config.get('MAIL_DEFAULT_SENDER', 'noreply@eduveg.com')
            reply_to = settings.email_reply_to or from_address
            
            # Prepare email subject
            subject = custom_subject or f"{title} - {datetime.now().strftime('%B %d, %Y')}"
            
            # Prepare email body
            if custom_message:
                email_body = f"""
                <p>{custom_message}</p>
                <p>Please find the attached {report_format.upper()} report.</p>
                <p>Report generated on: {datetime.now().strftime('%B %d, %Y %I:%M %p')}</p>
                <p>Best regards,<br>{from_name}</p>
                """
            else:
                email_body = f"""
                <p>Hello,</p>
                <p>Please find the attached {report_format.upper()} report: <strong>{title}</strong></p>
                <p>Report generated on: {datetime.now().strftime('%B %d, %Y %I:%M %p')}</p>
                <p>Best regards,<br>{from_name}</p>
                """
            
            # Create email message
            sender = f'{from_name} <{from_address}>'
            msg = Message(
                subject=subject,
                recipients=[recipient_email],
                html=email_body,
                sender=sender,
                reply_to=reply_to
            )
            
            # Attach report file
            file_buffer.seek(0)
            msg.attach(filename, content_type, file_buffer.read())
            
            # Send email asynchronously
            app = current_app._get_current_object()
            thread = Thread(target=send_report_email_async, args=(app, msg))
            thread.daemon = True
            thread.start()
            
            flash(f'Report sent successfully to {recipient_email}!', 'success')
            return redirect(url_for('reports.index'))
            
        except Exception as e:
            current_app.logger.error(f'Error sending report: {str(e)}')
            flash(f'Error sending report: {str(e)}', 'error')
    
    return render_template('reports/send.html', form=form)

