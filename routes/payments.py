"""
Payment management routes
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app, send_file, make_response
from flask_login import login_required, current_user
from extensions import db
from models import Payment, Loan, ServiceFee, AppSettings, User
from forms import PaymentForm, ServiceFeeForm, AdminCashPaymentForm, AdminCashServiceFeeForm
from utils import generate_payment_reference, generate_service_fee_reference, send_payment_confirmation_email
from datetime import datetime
import requests
import json
import qrcode
import io

payment_bp = Blueprint('payments', __name__)

@payment_bp.route('/')
@login_required
def index():
    """List all payments"""
    settings = AppSettings.get_settings()
    if current_user.role == 'admin':
        payments = Payment.query.order_by(Payment.created_at.desc()).all()
    else:
        if settings and not settings.parent_can_view_payments:
            flash('Payments access is currently disabled. Please contact support for assistance.', 'warning')
            return redirect(url_for('dashboard.index'))
        # Get payments for user's loans
        user_loans = Loan.query.filter_by(user_id=current_user.id).all()
        loan_ids = [loan.id for loan in user_loans]
        payments = Payment.query.filter(Payment.loan_id.in_(loan_ids)).order_by(Payment.created_at.desc()).all()
    
    return render_template('payments/list.html', payments=payments)

@payment_bp.route('/make', methods=['GET', 'POST'])
@login_required
def make():
    """Make a payment - Flutterwave only for clients, cash option for admins"""
    settings = AppSettings.get_settings()
    if current_user.role not in ('admin', 'parent'):
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    if current_user.role == 'parent' and settings and not settings.parent_can_view_payments:
        flash('Payments access is currently disabled. Please contact support.', 'warning')
        return redirect(url_for('dashboard.index'))

    # For parents: Only Flutterwave payment
    if current_user.role == 'parent':
        form = PaymentForm()
        
        # Populate loan choices
        loans = Loan.query.filter_by(user_id=current_user.id, status='active').all()
        form.loan_id.choices = [(l.id, f"{l.loan_number} - Balance: ₦{l.balance:,.2f}") for l in loans]
        
        # Pre-select loan if provided in query string
        loan_id_param = request.args.get('loan_id')
        if loan_id_param and request.method == 'GET':
            try:
                loan_id = int(loan_id_param)
                if any(l.id == loan_id for l in loans):
                    form.loan_id.data = loan_id
            except (ValueError, TypeError):
                pass
        
        if not loans:
            flash('No active loans available for payment.', 'info')
            return redirect(url_for('dashboard.index'))
        
        # Only Flutterwave payments are allowed for parents
        return render_template('payments/make.html', form=form, is_admin=False)
    
    # For admins: Show both Flutterwave and Cash options
    else:
        # Check if this is a cash payment request
        payment_type = request.args.get('type', 'flutterwave')  # 'flutterwave' or 'cash'
        
        if payment_type == 'cash':
            form = AdminCashPaymentForm()
            
            # Populate loan choices
            loans = Loan.query.filter_by(status='active').all()
            form.loan_id.choices = [(l.id, f"{l.loan_number} - {l.student.full_name if l.student else 'N/A'} - Balance: ₦{l.balance:,.2f}") for l in loans]
            
            # Pre-select loan if provided in query string
            loan_id_param = request.args.get('loan_id')
            if loan_id_param and request.method == 'GET':
                try:
                    loan_id = int(loan_id_param)
                    if any(l.id == loan_id for l in loans):
                        form.loan_id.data = loan_id
                except (ValueError, TypeError):
                    pass
            
            if form.validate_on_submit():
                loan = Loan.query.get_or_404(form.loan_id.data)
                amount = float(form.amount.data)
                
                # Validate amount
                if amount < 100:
                    flash('Minimum payment is ₦100.', 'error')
                    return render_template('payments/make_cash.html', form=form, is_admin=True)
                
                if amount > float(loan.balance):
                    flash(f'Payment amount cannot exceed loan balance of ₦{loan.balance:,.2f}.', 'error')
                    return render_template('payments/make_cash.html', form=form, is_admin=True)
                
                # Create payment record
                payment_ref = generate_payment_reference()
                transaction_ref = form.transaction_reference.data or payment_ref
                
                payment = Payment(
                    payment_reference=payment_ref,
                    loan_id=loan.id,
                    amount=amount,
                    payment_method='cash',
                    transaction_reference=transaction_ref,
                    status='completed',
                    payment_date=datetime.now(),
                    notes=form.notes.data or 'Cash payment recorded by admin'
                )
                
                db.session.add(payment)
                db.session.commit()
                db.session.refresh(loan)
                
                # Check if loan is fully paid
                if float(loan.balance) <= 0:
                    loan.status = 'completed'
                    db.session.commit()
                
                # Send payment confirmation email
                try:
                    send_payment_confirmation_email(loan.user, payment, payment_type='loan')
                except Exception as e:
                    current_app.logger.error(f'Failed to send payment confirmation email: {str(e)}')
                
                flash(f'Cash payment of ₦{amount:,.2f} recorded successfully!', 'success')
                return redirect(url_for('payments.view', payment_id=payment.id))
            
            if not loans:
                flash('No active loans available for payment.', 'info')
                return redirect(url_for('dashboard.index'))
            
            return render_template('payments/make_cash.html', form=form, is_admin=True)
        
        else:
            # Flutterwave payment for admin
            form = PaymentForm()
            
            # Populate loan choices
            loans = Loan.query.filter_by(status='active').all()
            form.loan_id.choices = [(l.id, f"{l.loan_number} - {l.student.full_name if l.student else 'N/A'} - Balance: ₦{l.balance:,.2f}") for l in loans]
            
            # Pre-select loan if provided in query string
            loan_id_param = request.args.get('loan_id')
            if loan_id_param and request.method == 'GET':
                try:
                    loan_id = int(loan_id_param)
                    if any(l.id == loan_id for l in loans):
                        form.loan_id.data = loan_id
                except (ValueError, TypeError):
                    pass
            
            if not loans:
                flash('No active loans available for payment.', 'info')
                return redirect(url_for('dashboard.index'))
            
            return render_template('payments/make.html', form=form, is_admin=True)

@payment_bp.route('/<int:payment_id>')
@login_required
def view(payment_id):
    """View payment details"""
    settings = AppSettings.get_settings()
    if current_user.role == 'admin':
        payment = Payment.query.get_or_404(payment_id)
    else:
        if settings and not settings.parent_can_view_payments:
            flash('Payments access is currently disabled. Please contact support.', 'warning')
            return redirect(url_for('dashboard.index'))
        payment = Payment.query.get_or_404(payment_id)
        if payment.loan.user_id != current_user.id:
            flash('Access denied.', 'error')
            return redirect(url_for('dashboard.index'))
    
    return render_template('payments/view.html', payment=payment)

@payment_bp.route('/<int:payment_id>/verify', methods=['POST'])
@login_required
def verify(payment_id):
    """Verify a payment (admin only)"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    payment = Payment.query.get_or_404(payment_id)
    action = request.form.get('action')
    
    if action == 'approve':
        payment.status = 'completed'
        
        # Check if loan is fully paid
        loan = payment.loan
        if loan.status == 'active' and float(loan.balance) <= 0:
            loan.status = 'completed'
        
        db.session.commit()
        flash('Payment verified and completed!', 'success')
    elif action == 'reject':
        payment.status = 'failed'
        db.session.commit()
        flash('Payment rejected.', 'info')
    
    return redirect(url_for('payments.view', payment_id=payment_id))

@payment_bp.route('/service-fee', methods=['GET', 'POST'])
@login_required
def pay_service_fee():
    """Pay service fee - Flutterwave only for clients, cash option for admins"""
    settings = AppSettings.get_settings()
    
    # For parents: Only Flutterwave payment
    if current_user.role == 'parent':
        if settings and not settings.parent_can_pay_service_fee:
            flash('Service fee payments are currently disabled. Please contact support.', 'warning')
            return redirect(url_for('dashboard.index'))
        # Check if already paid
        approved_fee = ServiceFee.query.filter_by(user_id=current_user.id, status='paid').first()
        if approved_fee:
            flash('You have already paid and your service fee has been approved. You can now apply for loans.', 'info')
            return redirect(url_for('dashboard.index'))
        
        # Check if there's a pending service fee
        pending_fee = ServiceFee.query.filter_by(user_id=current_user.id, status='pending').first()
        if pending_fee:
            flash('You have a pending service fee payment. Please wait for admin approval.', 'warning')
            return redirect(url_for('payments.view_service_fee', fee_id=pending_fee.id))
        
        form = ServiceFeeForm()
        service_fee_amount = settings.service_fee_amount or 0
        form.amount.render_kw = {'readonly': True}
        form.amount.data = service_fee_amount
        
        # Only Flutterwave payments are allowed for parents
        return render_template('payments/service_fee.html', form=form, service_fee_amount=service_fee_amount, is_admin=False)
    
    # For admins: Show cash payment option
    elif current_user.role == 'admin':
        payment_type = request.args.get('type', 'cash')  # 'cash' or 'flutterwave'
        
        if payment_type == 'cash':
            form = AdminCashServiceFeeForm()
            service_fee_amount = settings.service_fee_amount or 0
            form.amount.data = service_fee_amount
            
            if form.validate_on_submit():
                user_id = request.form.get('user_id')
                if not user_id:
                    flash('Please select a user.', 'error')
                    users = User.query.filter_by(role='parent').order_by(User.full_name).all()
                    return render_template('payments/service_fee_cash.html', form=form, service_fee_amount=service_fee_amount, users=users, is_admin=True)
                
                user = User.query.get_or_404(int(user_id))
                amount = float(form.amount.data)
                
                # Check if user already has a paid service fee
                existing_paid = ServiceFee.query.filter_by(user_id=user.id, status='paid').first()
                if existing_paid:
                    flash(f'User {user.full_name} has already paid the service fee.', 'warning')
                    return redirect(url_for('payments.view_service_fee', fee_id=existing_paid.id))
                
                # Create service fee record
                transaction_ref = form.transaction_reference.data or generate_service_fee_reference()
                
                service_fee = ServiceFee(
                    user_id=user.id,
                    amount=amount,
                    payment_method='cash',
                    transaction_reference=transaction_ref,
                    status='paid',
                    paid_at=datetime.now(),
                    notes=form.notes.data or 'Cash service fee payment recorded by admin'
                )
                
                db.session.add(service_fee)
                db.session.commit()
                
                # Send payment confirmation email
                try:
                    send_payment_confirmation_email(user, service_fee, payment_type='service_fee')
                except Exception as e:
                    current_app.logger.error(f'Failed to send payment confirmation email: {str(e)}')
                
                flash(f'Cash service fee payment of ₦{amount:,.2f} recorded successfully for {user.full_name}!', 'success')
                return redirect(url_for('payments.view_service_fee', fee_id=service_fee.id))
            
            # Get all users for selection
            users = User.query.filter_by(role='parent').order_by(User.full_name).all()
            return render_template('payments/service_fee_cash.html', form=form, service_fee_amount=service_fee_amount, users=users, is_admin=True)
        
        else:
            # Flutterwave payment for admin (if needed)
            form = ServiceFeeForm()
            service_fee_amount = settings.service_fee_amount or 0
            form.amount.render_kw = {'readonly': True}
            form.amount.data = service_fee_amount
            return render_template('payments/service_fee.html', form=form, service_fee_amount=service_fee_amount, is_admin=True)
    
    else:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))

@payment_bp.route('/service-fee/<int:fee_id>')
@login_required
def view_service_fee(fee_id):
    """View service fee payment"""
    service_fee = ServiceFee.query.get_or_404(fee_id)
    
    # Verify ownership
    if current_user.role != 'admin' and service_fee.user_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    return render_template('payments/view_service_fee.html', service_fee=service_fee)

@payment_bp.route('/service-fee/<int:fee_id>/verify', methods=['POST'])
@login_required
def verify_service_fee(fee_id):
    """Verify service fee payment (admin only)"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    service_fee = ServiceFee.query.get_or_404(fee_id)
    action = request.form.get('action')
    
    if action == 'approve':
        service_fee.status = 'paid'
        service_fee.paid_at = datetime.now()
        db.session.commit()
        flash('Service fee verified and completed!', 'success')
    elif action == 'reject':
        service_fee.status = 'failed'
        db.session.commit()
        flash('Service fee payment rejected.', 'info')
    
    return redirect(url_for('payments.view_service_fee', fee_id=fee_id))

@payment_bp.route('/service-fees')
@login_required
def list_service_fees():
    """List all service fee payments (admin only)"""
    if current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    # Get filter parameter
    status_filter = request.args.get('status', 'all')
    
    # Query service fees
    if status_filter == 'pending':
        service_fees = ServiceFee.query.filter_by(status='pending').order_by(ServiceFee.created_at.desc()).all()
    elif status_filter == 'paid':
        service_fees = ServiceFee.query.filter_by(status='paid').order_by(ServiceFee.created_at.desc()).all()
    elif status_filter == 'failed':
        service_fees = ServiceFee.query.filter_by(status='failed').order_by(ServiceFee.created_at.desc()).all()
    else:
        service_fees = ServiceFee.query.order_by(ServiceFee.created_at.desc()).all()
    
    # Get counts for each status
    pending_count = ServiceFee.query.filter_by(status='pending').count()
    paid_count = ServiceFee.query.filter_by(status='paid').count()
    failed_count = ServiceFee.query.filter_by(status='failed').count()
    total_count = ServiceFee.query.count()
    
    return render_template('payments/service_fees_list.html',
                         service_fees=service_fees,
                         status_filter=status_filter,
                         pending_count=pending_count,
                         paid_count=paid_count,
                         failed_count=failed_count,
                         total_count=total_count)

# Flutterwave Payment Routes
@payment_bp.route('/flutterwave/initialize', methods=['POST'])
@login_required
def initialize_flutterwave_payment():
    """Initialize Flutterwave payment"""
    try:
        data = request.get_json()
        payment_type = data.get('payment_type')  # 'loan' or 'service_fee'
        amount = float(data.get('amount', 0))
        loan_id = data.get('loan_id')
        service_fee_id = data.get('service_fee_id')
        
        if amount <= 0:
            return jsonify({'status': 'error', 'message': 'Invalid amount'}), 400
        
        # Get Flutterwave config
        public_key = current_app.config.get('FLUTTERWAVE_PUBLIC_KEY')
        secret_key = current_app.config.get('FLUTTERWAVE_SECRET_KEY')
        environment = current_app.config.get('FLUTTERWAVE_ENVIRONMENT', 'sandbox')
        
        if not public_key or not secret_key:
            return jsonify({'status': 'error', 'message': 'Flutterwave is not configured'}), 500
        
        # Base URL based on environment
        base_url = 'https://api.flutterwave.com' if environment == 'live' else 'https://api.flutterwave.com'
        
        # Get user details
        user = User.query.get(current_user.id)
        email = user.email
        name = user.full_name or email.split('@')[0]
        phone = user.phone or '+2348000000000'
        
        # Create payment reference
        if payment_type == 'loan':
            payment_ref = generate_payment_reference()
            tx_ref = f"LOAN-{payment_ref}"
            title = f"Loan Payment - {payment_ref}"
            description = f"Loan installment payment"
        else:
            payment_ref = generate_service_fee_reference()
            tx_ref = f"SERVICE-{payment_ref}"
            title = f"Service Fee Payment - {payment_ref}"
            description = f"Service fee payment"
        
        # Prepare Flutterwave payment data
        payment_data = {
            "tx_ref": tx_ref,
            "amount": amount,
            "currency": "NGN",
            "redirect_url": request.host_url.rstrip('/') + url_for('payments.flutterwave_callback'),
            "payment_options": "card, banktransfer, ussd, account",
            "customer": {
                "email": email,
                "phonenumber": phone,
                "name": name
            },
            "customizations": {
                "title": title,
                "description": description,
                "logo": request.host_url.rstrip('/') + url_for('static', filename='images/logo.svg')
            },
            "meta": {
                "payment_type": payment_type,
                "user_id": current_user.id,
                "loan_id": loan_id,
                "service_fee_id": service_fee_id,
                "payment_ref": payment_ref
            }
        }
        
        # Make API call to Flutterwave
        headers = {
            'Authorization': f'Bearer {secret_key}',
            'Content-Type': 'application/json'
        }
        
        response = requests.post(
            f'{base_url}/v3/payments',
            headers=headers,
            json=payment_data
        )
        
        if response.status_code == 200:
            result = response.json()
            if result.get('status') == 'success':
                return jsonify({
                    'status': 'success',
                    'data': {
                        'link': result['data']['link'],
                        'tx_ref': tx_ref,
                        'payment_ref': payment_ref
                    }
                })
            else:
                return jsonify({'status': 'error', 'message': result.get('message', 'Payment initialization failed')}), 400
        else:
            return jsonify({'status': 'error', 'message': 'Failed to initialize payment'}), 500
            
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@payment_bp.route('/flutterwave/callback')
@login_required
def flutterwave_callback():
    """Handle Flutterwave payment callback"""
    try:
        tx_ref = request.args.get('tx_ref')
        transaction_id = request.args.get('transaction_id')
        status = request.args.get('status')
        
        if not tx_ref:
            flash('Invalid payment callback', 'error')
            return redirect(url_for('dashboard.index'))
        
        # Get Flutterwave config
        secret_key = current_app.config.get('FLUTTERWAVE_SECRET_KEY')
        environment = current_app.config.get('FLUTTERWAVE_ENVIRONMENT', 'sandbox')
        base_url = 'https://api.flutterwave.com' if environment == 'live' else 'https://api.flutterwave.com'
        
        # Verify transaction with Flutterwave
        headers = {
            'Authorization': f'Bearer {secret_key}',
            'Content-Type': 'application/json'
        }
        
        verify_response = requests.get(
            f'{base_url}/v3/transactions/{transaction_id}/verify',
            headers=headers
        )
        
        if verify_response.status_code == 200:
            verify_data = verify_response.json()
            
            if verify_data.get('status') == 'success':
                transaction_data = verify_data.get('data', {})
                payment_status = transaction_data.get('status', '').lower()
                amount = float(transaction_data.get('amount', 0))
                currency = transaction_data.get('currency', 'NGN')
                
                # Extract metadata
                meta = transaction_data.get('meta', {})
                payment_type = meta.get('payment_type')
                user_id = meta.get('user_id')
                loan_id = meta.get('loan_id')
                service_fee_id = meta.get('service_fee_id')
                payment_ref = meta.get('payment_ref')
                
                # Convert user_id to int if it's a string (Flutterwave may return it as string)
                if user_id is not None:
                    try:
                        user_id = int(user_id)
                    except (ValueError, TypeError):
                        pass
                
                # Verify user - if metadata doesn't have user_id, proceed with current user
                # This handles cases where metadata might not be properly stored
                if user_id is not None and user_id != current_user.id:
                    flash('Payment verification failed: User mismatch', 'error')
                    return redirect(url_for('dashboard.index'))
                
                if payment_status == 'successful':
                    # Process successful payment
                    # If metadata is missing, try to extract from tx_ref
                    if not payment_type and tx_ref:
                        if tx_ref.startswith('LOAN-'):
                            payment_type = 'loan'
                            payment_ref = tx_ref.replace('LOAN-', '')
                        elif tx_ref.startswith('SERVICE-'):
                            payment_type = 'service_fee'
                            payment_ref = tx_ref.replace('SERVICE-', '')
                    
                    if payment_type == 'loan' and loan_id:
                        # Convert loan_id to int if it's a string
                        try:
                            loan_id = int(loan_id)
                        except (ValueError, TypeError):
                            loan_id = None
                        
                        if loan_id:
                            loan = Loan.query.get(loan_id)
                            if loan and loan.user_id == current_user.id:
                                # Check if payment already exists
                                existing_payment = None
                                if payment_ref:
                                    existing_payment = Payment.query.filter_by(
                                        payment_reference=payment_ref
                                    ).first()
                                
                                # Also check by transaction_id to avoid duplicates
                                if not existing_payment:
                                    existing_payment = Payment.query.filter_by(
                                        transaction_reference=transaction_id
                                    ).first()
                                
                                if not existing_payment:
                                    # Generate payment reference if not available
                                    if not payment_ref:
                                        payment_ref = generate_payment_reference()
                                    
                                    payment = Payment(
                                        payment_reference=payment_ref,
                                        loan_id=loan.id,
                                        amount=amount,
                                        payment_method='flutterwave',
                                        transaction_reference=transaction_id,
                                        status='completed',
                                        payment_date=datetime.now(),
                                        notes=f'Flutterwave payment - {tx_ref}'
                                    )
                                    db.session.add(payment)
                                    
                                    # Commit payment first so balance calculation includes it
                                    db.session.commit()
                                    
                                    # Refresh loan to get updated balance
                                    db.session.refresh(loan)
                                    
                                    # Check if loan is fully paid (balance is a computed property)
                                    if float(loan.balance) <= 0:
                                        loan.status = 'completed'
                                        db.session.commit()
                                    
                                    # Send payment confirmation email
                                    try:
                                        send_payment_confirmation_email(current_user, payment, payment_type='loan')
                                    except Exception as e:
                                        # Log error but don't fail payment
                                        current_app.logger.error(f'Failed to send payment confirmation email: {str(e)}')
                                    
                                    flash('Payment completed successfully!', 'success')
                                    return redirect(url_for('payments.view', payment_id=payment.id))
                                else:
                                    flash('Payment already processed', 'info')
                                    return redirect(url_for('payments.view', payment_id=existing_payment.id))
                            else:
                                flash('Invalid loan for payment', 'error')
                                return redirect(url_for('dashboard.index'))
                        else:
                            flash('Loan ID not found in payment data', 'error')
                            return redirect(url_for('dashboard.index'))
                    
                    elif payment_type == 'service_fee':
                        # Create or update service fee payment
                        # Convert service_fee_id to int if it's a string
                        if service_fee_id:
                            try:
                                service_fee_id = int(service_fee_id)
                            except (ValueError, TypeError):
                                service_fee_id = None
                        
                        if service_fee_id:
                            service_fee = ServiceFee.query.get(service_fee_id)
                            if service_fee and service_fee.user_id == current_user.id:
                                service_fee.status = 'paid'
                                service_fee.paid_at = datetime.now()
                                service_fee.transaction_reference = transaction_id
                                service_fee.payment_method = 'flutterwave'
                                db.session.commit()
                                
                                # Send payment confirmation email
                                try:
                                    send_payment_confirmation_email(current_user, service_fee, payment_type='service_fee')
                                except Exception as e:
                                    # Log error but don't fail payment
                                    current_app.logger.error(f'Failed to send payment confirmation email: {str(e)}')
                                
                                flash('Service fee payment completed successfully!', 'success')
                                return redirect(url_for('payments.view_service_fee', fee_id=service_fee.id))
                        
                        # Check if payment already exists by transaction_id
                        existing_fee = ServiceFee.query.filter_by(
                            transaction_reference=transaction_id
                        ).first()
                        
                        if existing_fee:
                            if existing_fee.user_id == current_user.id:
                                existing_fee.status = 'paid'
                                existing_fee.paid_at = datetime.now()
                                existing_fee.payment_method = 'flutterwave'
                                db.session.commit()
                                
                                # Send payment confirmation email
                                try:
                                    send_payment_confirmation_email(current_user, existing_fee, payment_type='service_fee')
                                except Exception as e:
                                    # Log error but don't fail payment
                                    current_app.logger.error(f'Failed to send payment confirmation email: {str(e)}')
                                
                                flash('Service fee payment completed successfully!', 'success')
                                return redirect(url_for('payments.view_service_fee', fee_id=existing_fee.id))
                            else:
                                flash('Service fee payment belongs to another user', 'error')
                                return redirect(url_for('dashboard.index'))
                        
                        # Create new service fee payment
                        settings = AppSettings.get_settings()
                        service_fee = ServiceFee(
                            user_id=current_user.id,
                            amount=amount,
                            payment_method='flutterwave',
                            transaction_reference=transaction_id,
                            status='paid'
                        )
                        db.session.add(service_fee)
                        db.session.commit()
                        
                        # Send payment confirmation email
                        try:
                            send_payment_confirmation_email(current_user, service_fee, payment_type='service_fee')
                        except Exception as e:
                            # Log error but don't fail payment
                            current_app.logger.error(f'Failed to send payment confirmation email: {str(e)}')
                        
                        flash('Service fee payment completed successfully!', 'success')
                        return redirect(url_for('payments.view_service_fee', fee_id=service_fee.id))
                else:
                    flash(f'Payment was not successful. Status: {payment_status}', 'error')
                    return redirect(url_for('dashboard.index'))
            else:
                flash('Payment verification failed', 'error')
                return redirect(url_for('dashboard.index'))
        else:
            flash('Failed to verify payment', 'error')
            return redirect(url_for('dashboard.index'))
            
    except Exception as e:
        flash(f'Error processing payment: {str(e)}', 'error')
        return redirect(url_for('dashboard.index'))


@payment_bp.route('/<int:payment_id>/qr-code')
@login_required
def payment_qr_code(payment_id):
    """Generate QR code for payment receipt"""
    payment = Payment.query.get_or_404(payment_id)
    
    # Check access
    if current_user.role != 'admin' and payment.loan.user_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    # Only generate QR code for completed payments
    if payment.status != 'completed':
        flash('QR code is only available for completed payments.', 'warning')
        return redirect(url_for('payments.view', payment_id=payment_id))
    
    # Create QR code data - include payment reference and transaction reference
    qr_data = f"Payment Reference: {payment.payment_reference}\n"
    if payment.transaction_reference:
        qr_data += f"Transaction Reference: {payment.transaction_reference}\n"
    qr_data += f"Amount: ₦{float(payment.amount):,.2f}\n"
    qr_data += f"Date: {payment.payment_date.strftime('%Y-%m-%d %H:%M') if payment.payment_date else 'N/A'}\n"
    qr_data += f"Loan: {payment.loan.loan_number if payment.loan else 'N/A'}\n"
    qr_data += f"Search: {request.host_url}search?q={payment.payment_reference}"
    
    # Generate QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    # Create image
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Save to bytes
    img_io = io.BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    
    return send_file(img_io, mimetype='image/png')


@payment_bp.route('/service-fee/<int:fee_id>/qr-code')
@login_required
def service_fee_qr_code(fee_id):
    """Generate QR code for service fee receipt"""
    service_fee = ServiceFee.query.get_or_404(fee_id)
    
    # Check access
    if current_user.role != 'admin' and service_fee.user_id != current_user.id:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard.index'))
    
    # Only generate QR code for paid service fees
    if service_fee.status != 'paid':
        flash('QR code is only available for paid service fees.', 'warning')
        return redirect(url_for('payments.view_service_fee', fee_id=fee_id))
    
    # Create QR code data
    qr_data = f"Service Fee Payment\n"
    if service_fee.transaction_reference:
        qr_data += f"Transaction Reference: {service_fee.transaction_reference}\n"
    qr_data += f"Amount: ₦{float(service_fee.amount):,.2f}\n"
    qr_data += f"Date: {service_fee.paid_at.strftime('%Y-%m-%d %H:%M') if service_fee.paid_at else service_fee.created_at.strftime('%Y-%m-%d %H:%M')}\n"
    qr_data += f"User: {service_fee.user.email if service_fee.user else 'N/A'}\n"
    if service_fee.transaction_reference:
        qr_data += f"Search: {request.host_url}search?q={service_fee.transaction_reference}"
    
    # Generate QR code
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    
    # Create image
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Save to bytes
    img_io = io.BytesIO()
    img.save(img_io, 'PNG')
    img_io.seek(0)
    
    return send_file(img_io, mimetype='image/png')

