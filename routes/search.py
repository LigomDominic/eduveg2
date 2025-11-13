"""
Global search functionality for EduVeg
"""
from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from extensions import db
from models import User, School, Student, Loan, Payment, ServiceFee
from sqlalchemy import or_, func
from datetime import datetime

search_bp = Blueprint('search', __name__)


@search_bp.route('/', methods=['GET', 'POST'])
@login_required
def index():
    """Global search page"""
    query = request.args.get('q', '').strip()
    results = {}
    
    if query and len(query) >= 2:  # Minimum 2 characters
        results = perform_search(query, current_user)
    
    return render_template('search/index.html', query=query, results=results)


@search_bp.route('/api', methods=['GET'])
@login_required
def api_search():
    """API endpoint for search (returns JSON)"""
    query = request.args.get('q', '').strip()
    
    if not query or len(query) < 2:
        return jsonify({'error': 'Query must be at least 2 characters'}), 400
    
    results = perform_search(query, current_user)
    return jsonify(results)


def perform_search(query, user):
    """
    Perform global search across all entities
    
    Args:
        query: Search query string
        user: Current user (for access control)
    
    Returns:
        Dictionary with search results grouped by type
    """
    results = {
        'users': [],
        'schools': [],
        'students': [],
        'loans': [],
        'payments': [],
        'service_fees': []
    }
    
    # Search Users
    if user.role == 'admin':
        users = User.query.filter(
            or_(
                User.full_name.ilike(f'%{query}%'),
                User.email.ilike(f'%{query}%'),
                User.phone.ilike(f'%{query}%')
            )
        ).limit(10).all()
        results['users'] = [{
            'id': u.id,
            'name': u.full_name or 'N/A',
            'email': u.email,
            'phone': u.phone or 'N/A',
            'role': u.role,
            'type': 'User'
        } for u in users]
    
    # Search Schools
    if user.role == 'admin':
        schools = School.query.filter(
            or_(
                School.name.ilike(f'%{query}%'),
                School.address.ilike(f'%{query}%'),
                School.email.ilike(f'%{query}%'),
                School.phone.ilike(f'%{query}%')
            )
        ).limit(10).all()
        results['schools'] = [{
            'id': s.id,
            'name': s.name,
            'address': s.address or 'N/A',
            'email': s.email or 'N/A',
            'phone': s.phone or 'N/A',
            'type': 'School'
        } for s in schools]
    
    # Search Students - search by first_name, middle_name, last_name, class_level, and admission_number
    student_filters = [
        Student.first_name.ilike(f'%{query}%'),
        Student.middle_name.ilike(f'%{query}%'),
        Student.last_name.ilike(f'%{query}%'),
        Student.class_level.ilike(f'%{query}%')
    ]
    # Add admission_number search if the column exists
    if hasattr(Student, 'admission_number'):
        student_filters.append(Student.admission_number.ilike(f'%{query}%'))
    
    if user.role == 'admin':
        students = Student.query.filter(or_(*student_filters)).limit(10).all()
    else:
        # Parents can only search their own students
        students = Student.query.filter_by(parent_id=user.id).filter(or_(*student_filters)).limit(10).all()
    
    results['students'] = [{
        'id': s.id,
        'name': s.full_name,
        'admission_number': s.admission_number if hasattr(s, 'admission_number') else None,
        'school': s.school.name if s.school else 'N/A',
        'class_level': s.class_level or 'N/A',
        'parent': s.parent.full_name if s.parent else 'N/A',
        'type': 'Student'
    } for s in students]
    
    # Search Loans - also search by student name
    if user.role == 'admin':
        # Search by loan number
        loans_by_number = Loan.query.filter(
            or_(
                Loan.loan_number.ilike(f'%{query}%'),
                Loan.loan_number == query.upper()
            )
        ).limit(10).all()
        # Search by student name (using actual columns, not property)
        loans_by_student = Loan.query.join(Student).filter(
            or_(
                Student.first_name.ilike(f'%{query}%'),
                Student.middle_name.ilike(f'%{query}%'),
                Student.last_name.ilike(f'%{query}%')
            )
        ).limit(10).all()
        # Combine and remove duplicates
        loan_ids = set()
        loans = []
        for loan in loans_by_number + loans_by_student:
            if loan.id not in loan_ids:
                loan_ids.add(loan.id)
                loans.append(loan)
                if len(loans) >= 10:
                    break
    else:
        # Parents can only search their own loans
        loans_by_number = Loan.query.filter_by(user_id=user.id).filter(
            or_(
                Loan.loan_number.ilike(f'%{query}%'),
                Loan.loan_number == query.upper()
            )
        ).limit(10).all()
        loans_by_student = Loan.query.filter_by(user_id=user.id).join(Student).filter(
            or_(
                Student.first_name.ilike(f'%{query}%'),
                Student.middle_name.ilike(f'%{query}%'),
                Student.last_name.ilike(f'%{query}%')
            )
        ).limit(10).all()
        # Combine and remove duplicates
        loan_ids = set()
        loans = []
        for loan in loans_by_number + loans_by_student:
            if loan.id not in loan_ids:
                loan_ids.add(loan.id)
                loans.append(loan)
                if len(loans) >= 10:
                    break
    
    results['loans'] = [{
        'id': l.id,
        'loan_number': l.loan_number,
        'student': l.student.full_name if l.student else 'N/A',
        'school': l.school.name if l.school else 'N/A',
        'amount': float(l.loan_amount),
        'status': l.status,
        'type': 'Loan'
    } for l in loans]
    
    # Search Payments
    if user.role == 'admin':
        payments = Payment.query.filter(
            or_(
                Payment.payment_reference.ilike(f'%{query}%'),
                Payment.payment_reference == query.upper(),
                Payment.transaction_reference.ilike(f'%{query}%'),
                Payment.transaction_reference == query.upper()
            )
        ).limit(10).all()
    else:
        # Parents can only search their own payments
        user_loans = Loan.query.filter_by(user_id=user.id).all()
        loan_ids = [loan.id for loan in user_loans]
        payments = Payment.query.filter(Payment.loan_id.in_(loan_ids)).filter(
            or_(
                Payment.payment_reference.ilike(f'%{query}%'),
                Payment.payment_reference == query.upper(),
                Payment.transaction_reference.ilike(f'%{query}%'),
                Payment.transaction_reference == query.upper()
            )
        ).limit(10).all()
    
    results['payments'] = [{
        'id': p.id,
        'payment_reference': p.payment_reference,
        'transaction_reference': p.transaction_reference or 'N/A',
        'loan_number': p.loan.loan_number if p.loan else 'N/A',
        'amount': float(p.amount),
        'status': p.status,
        'date': p.payment_date.strftime('%Y-%m-%d') if p.payment_date else 'N/A',
        'type': 'Payment'
    } for p in payments]
    
    # Search Service Fees
    if user.role == 'admin':
        service_fees = ServiceFee.query.filter(
            or_(
                ServiceFee.transaction_reference.ilike(f'%{query}%'),
                ServiceFee.transaction_reference == query.upper()
            )
        ).limit(10).all()
    else:
        # Parents can only search their own service fees
        service_fees = ServiceFee.query.filter_by(user_id=user.id).filter(
            or_(
                ServiceFee.transaction_reference.ilike(f'%{query}%'),
                ServiceFee.transaction_reference == query.upper()
            )
        ).limit(10).all()
    
    results['service_fees'] = [{
        'id': sf.id,
        'transaction_reference': sf.transaction_reference or 'N/A',
        'user': sf.user.full_name if sf.user else 'N/A',
        'amount': float(sf.amount),
        'status': sf.status,
        'date': sf.created_at.strftime('%Y-%m-%d') if sf.created_at else 'N/A',
        'type': 'Service Fee'
    } for sf in service_fees]
    
    # Calculate total results
    total_results = sum(len(v) for v in results.values())
    results['total'] = total_results
    
    return results

