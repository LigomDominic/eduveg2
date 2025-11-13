"""
WTForms for EduVeg Platform
"""
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, TextAreaField, SelectField, DecimalField, IntegerField, DateField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email, Length, NumberRange, ValidationError, Optional
from wtforms.widgets import TextArea
from datetime import date
from utils import NIGERIAN_STATES, IDENTIFICATION_TYPES

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])

class RegisterForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired(), Length(min=3, max=200)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Phone Number', validators=[DataRequired(), Length(min=10, max=20)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired()])
    address = TextAreaField('Address', validators=[Optional()])
    
    def validate_confirm_password(self, field):
        if field.data != self.password.data:
            raise ValidationError('Passwords must match.')

class SchoolForm(FlaskForm):
    name = StringField('School Name', validators=[DataRequired(), Length(min=3, max=200)])
    school_code = StringField('School Code', validators=[DataRequired(), Length(min=3, max=50)])
    address = TextAreaField('Address', validators=[DataRequired()])
    state = SelectField('State', choices=[(s, s) for s in NIGERIAN_STATES], validators=[DataRequired()])
    lga = StringField('Local Government Area', validators=[Optional()])
    curriculum = SelectField('Curriculum', choices=[('Nigerian', 'Nigerian'), ('British', 'British'), ('American', 'American')], default='Nigerian')
    school_type = SelectField('School Type', choices=[('Primary', 'Primary'), ('Secondary', 'Secondary'), ('Tertiary', 'Tertiary'), ('Mixed', 'Mixed')], validators=[DataRequired()])
    phone = StringField('Phone Number', validators=[Optional()])
    email = StringField('Email', validators=[Optional(), Email()])

class StudentForm(FlaskForm):
    first_name = StringField('First Name', validators=[DataRequired(), Length(min=2, max=100)])
    last_name = StringField('Last Name', validators=[DataRequired(), Length(min=2, max=100)])
    middle_name = StringField('Middle Name', validators=[Optional()])
    date_of_birth = DateField('Date of Birth', validators=[DataRequired()])
    admission_number = StringField('Admission Number', validators=[Optional()])
    class_level = SelectField('Class Level', choices=[], validators=[DataRequired()])
    academic_session = StringField('Academic Session', validators=[DataRequired()], default='2024/2025')
    school_id = SelectField('School', coerce=int, validators=[DataRequired()])
    
    def validate_date_of_birth(self, field):
        if field.data and field.data > date.today():
            raise ValidationError('Date of birth cannot be in the future.')
        if field.data and (date.today() - field.data).days < 365 * 3:
            raise ValidationError('Student must be at least 3 years old.')

class LoanApplicationForm(FlaskForm):
    student_id = SelectField('Student', coerce=int, validators=[DataRequired()])
    loan_amount = DecimalField('Loan Amount (₦)', validators=[DataRequired(), NumberRange(min=1000, message='Minimum loan amount is ₦1,000')], places=2)
    interest_rate = DecimalField('Interest Rate (%)',
                                 validators=[Optional(), NumberRange(min=0, max=100)],
                                 places=2,
                                 default=0.00,
                                 render_kw={'readonly': True, 'type': 'hidden'})
    installment_count = IntegerField('Number of Installments', default=3,
                                     validators=[DataRequired(), NumberRange(min=3, max=3, message='Installment duration is fixed at 3 months.')],
                                     render_kw={'readonly': True, 'type': 'hidden'})
    identification_type = SelectField('Means of Identification', choices=IDENTIFICATION_TYPES, validators=[DataRequired()])
    identification_number = StringField('Identification Number', validators=[DataRequired(), Length(min=4, max=120)])
    identification_document = FileField('Upload Identification Document', validators=[DataRequired(), FileAllowed(['jpg', 'jpeg', 'png', 'pdf'], 'Allowed file types: jpg, jpeg, png, pdf')])
    passport_photo = FileField('Passport Photograph', validators=[DataRequired(), FileAllowed(['jpg', 'jpeg', 'png'], 'Upload a clear passport photo (jpg, jpeg, png).')])
    guarantor_name = StringField('Guarantor Full Name', validators=[DataRequired(), Length(min=3, max=200)])
    guarantor_address = TextAreaField('Guarantor Address', validators=[DataRequired(), Length(min=10)])
    guarantor_identification_type = SelectField('Guarantor Means of Identification', choices=IDENTIFICATION_TYPES, validators=[DataRequired()])
    guarantor_identification_number = StringField('Guarantor Identification Number', validators=[DataRequired(), Length(min=4, max=120)])
    guarantor_identification_document = FileField('Guarantor Identification Document', validators=[DataRequired(), FileAllowed(['jpg', 'jpeg', 'png', 'pdf'], 'Allowed file types: jpg, jpeg, png, pdf')])
    
    def validate_installment_count(self, field):
        if field.data != 3:
            raise ValidationError('Installment duration is fixed at 3 months.')

class PaymentForm(FlaskForm):
    """Payment form for clients - Flutterwave only"""
    loan_id = SelectField('Loan', coerce=int, validators=[DataRequired()])
    amount = DecimalField('Payment Amount (₦)', validators=[DataRequired(), NumberRange(min=100, message='Minimum payment is ₦100')], places=2)

class AdminCashPaymentForm(FlaskForm):
    """Admin cash payment form for recording cash payments"""
    loan_id = SelectField('Loan', coerce=int, validators=[DataRequired()])
    amount = DecimalField('Payment Amount (₦)', validators=[DataRequired(), NumberRange(min=100, message='Minimum payment is ₦100')], places=2)
    transaction_reference = StringField('Receipt/Reference Number', validators=[Optional(), Length(max=100)], 
                                        render_kw={'placeholder': 'Optional: Receipt number or reference'})
    notes = TextAreaField('Notes', validators=[Optional()], render_kw={'rows': 3, 'placeholder': 'Optional notes about this cash payment'})

class ServiceFeeForm(FlaskForm):
    """Service fee form for clients - Flutterwave only"""
    amount = DecimalField('Service Fee Amount (₦)', validators=[DataRequired(), NumberRange(min=0, message='Amount cannot be negative')], places=2)

class AdminCashServiceFeeForm(FlaskForm):
    """Admin cash service fee payment form for recording cash payments"""
    amount = DecimalField('Service Fee Amount (₦)', validators=[DataRequired(), NumberRange(min=0, message='Amount cannot be negative')], places=2)
    transaction_reference = StringField('Receipt/Reference Number', validators=[Optional(), Length(max=100)], 
                                        render_kw={'placeholder': 'Optional: Receipt number or reference'})
    notes = TextAreaField('Notes', validators=[Optional()], render_kw={'rows': 3, 'placeholder': 'Optional notes about this cash payment'})

class UserUpdateForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired(), Length(min=3, max=200)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Phone Number', validators=[DataRequired(), Length(min=10, max=20)])
    address = TextAreaField('Address', validators=[Optional()])
    state = SelectField('State', choices=[('', 'Select State')] + [(s, s) for s in NIGERIAN_STATES], validators=[Optional()])
    lga = StringField('Local Government Area (LGA)', validators=[Optional(), Length(max=100)])
    city = StringField('City', validators=[Optional(), Length(max=100)])
    postal_code = StringField('Postal Code', validators=[Optional(), Length(max=20)])
    date_of_birth = DateField('Date of Birth', validators=[Optional()])
    gender = SelectField('Gender', choices=[('', 'Select Gender'), ('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')], validators=[Optional()])
    profile_picture = FileField('Profile Picture', validators=[FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Only image files (jpg, jpeg, png, gif) are allowed!')])
    bio = TextAreaField('Bio/About', validators=[Optional(), Length(max=500)])
    
    def validate_date_of_birth(self, field):
        if field.data and field.data > date.today():
            raise ValidationError('Date of birth cannot be in the future.')
        if field.data and (date.today() - field.data).days < 365 * 18:
            raise ValidationError('User must be at least 18 years old.')

class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[Optional()])
    new_password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired()])
    
    def validate_confirm_password(self, field):
        if field.data != self.new_password.data:
            raise ValidationError('Passwords must match.')


class SettingsForm(FlaskForm):
    """Application settings form for feature toggles"""
    parent_can_view_loans = BooleanField('Allow parents to view loans')
    parent_can_apply_loans = BooleanField('Allow parents to apply for loans')
    parent_can_manage_students = BooleanField('Allow parents to manage students')
    parent_can_view_payments = BooleanField('Allow parents to view payments')
    parent_can_pay_service_fee = BooleanField('Allow parents to pay service fees')
    school_admin_can_view_loans = BooleanField('Allow school admins to view loans')
    school_admin_can_view_students = BooleanField('Allow school admins to view students')
    school_admin_can_manage_school = BooleanField('Allow school admins to manage school profiles')
    maintenance_mode = BooleanField('Enable maintenance mode (show maintenance notice to non-admins)')
    service_fee_amount = DecimalField('Service Fee Amount (₦)', validators=[DataRequired(), NumberRange(min=0, message='Amount must be non-negative')], places=2)
    default_interest_rate = DecimalField('Default Interest Rate (%)', validators=[DataRequired(), NumberRange(min=0, max=100, message='Interest rate must be between 0 and 100')], places=2)
    landing_hero_title = StringField('Hero Title', validators=[Optional(), Length(max=200)])
    landing_hero_subtitle = TextAreaField('Hero Subtitle', validators=[Optional()])
    landing_primary_cta_label = StringField('Primary CTA Label', validators=[Optional(), Length(max=120)])
    landing_primary_cta_url = StringField('Primary CTA URL', validators=[Optional(), Length(max=255)])
    landing_secondary_cta_label = StringField('Secondary CTA Label', validators=[Optional(), Length(max=120)])
    landing_secondary_cta_url = StringField('Secondary CTA URL', validators=[Optional(), Length(max=255)])
    landing_support_email = StringField('Support Email', validators=[Optional(), Email()])
    landing_support_phone = StringField('Support Phone', validators=[Optional(), Length(max=50)])
    landing_feature_parent_title = StringField('Parent Feature Title', validators=[Optional(), Length(max=150)])
    landing_feature_parent_text = TextAreaField('Parent Feature Description', validators=[Optional()])
    landing_feature_school_title = StringField('School Feature Title', validators=[Optional(), Length(max=150)])
    landing_feature_school_text = TextAreaField('School Feature Description', validators=[Optional()])
    landing_feature_finance_title = StringField('Finance Feature Title', validators=[Optional(), Length(max=150)])
    landing_feature_finance_text = TextAreaField('Finance Feature Description', validators=[Optional()])
    landing_clients_intro = TextAreaField('Clients Intro Text', validators=[Optional()])
    landing_clients_parent_text = TextAreaField('Parents Audience Description', validators=[Optional()])
    landing_clients_school_text = TextAreaField('Schools Audience Description', validators=[Optional()])
    landing_clients_finance_text = TextAreaField('Finance Partners Audience Description', validators=[Optional()])
    landing_capability_one_text = TextAreaField('Key Capability #1', validators=[Optional()])
    landing_capability_two_text = TextAreaField('Key Capability #2', validators=[Optional()])
    landing_capability_three_text = TextAreaField('Key Capability #3', validators=[Optional()])
    landing_contact_headline = StringField('Contact Headline', validators=[Optional(), Length(max=200)])
    landing_contact_subheadline = TextAreaField('Contact Subheadline', validators=[Optional()])
    landing_hero_image = FileField('Hero Illustration Image', validators=[Optional(), FileAllowed(['jpg', 'jpeg', 'png', 'gif', 'svg'], 'Supported formats: jpg, jpeg, png, gif, svg')])
    # Email notification settings
    email_notifications_enabled = BooleanField('Enable Email Notifications')
    email_send_welcome = BooleanField('Send Welcome Email on Registration')
    email_send_payment_confirmation = BooleanField('Send Payment Confirmation Emails')
    email_send_loan_approval = BooleanField('Send Loan Approval Emails')
    email_from_name = StringField('Email From Name', validators=[Optional(), Length(max=100)])
    email_from_address = StringField('Email From Address', validators=[Optional(), Email(), Length(max=120)])
    email_reply_to = StringField('Reply-To Address', validators=[Optional(), Email(), Length(max=120)])
    # Email message body templates
    email_welcome_body = TextAreaField('Welcome Email Message Body', validators=[Optional()], render_kw={'rows': 8})
    email_payment_confirmation_body = TextAreaField('Payment Confirmation Email Message Body', validators=[Optional()], render_kw={'rows': 8})
    email_loan_approval_body = TextAreaField('Loan Approval Email Message Body', validators=[Optional()], render_kw={'rows': 8})
    submit = SubmitField('Save Settings')


class ClassLevelForm(FlaskForm):
    name = StringField('Class Level Name', validators=[DataRequired(), Length(min=2, max=100)])
    category = StringField('Category (Optional)', validators=[Optional(), Length(max=100)])
    description = TextAreaField('Description', validators=[Optional(), Length(max=255)])
    submit = SubmitField('Save')


class ClassLevelForm(FlaskForm):
    name = StringField('Class Level Name', validators=[DataRequired(), Length(min=2, max=100)])
    category = SelectField('Category', choices=[
        ('', 'Select Category (optional)'),
        ('primary', 'Primary'),
        ('junior_secondary', 'Junior Secondary'),
        ('senior_secondary', 'Senior Secondary'),
        ('tertiary', 'Tertiary'),
        ('other', 'Other')
    ], validators=[Optional()])
    display_order = IntegerField('Display Order', validators=[Optional()], default=0)
    description = TextAreaField('Description', validators=[Optional()], render_kw={'rows': 3})
    is_active = BooleanField('Active', default=True)
    submit = SubmitField('Save Class Level')


class SendReportForm(FlaskForm):
    """Form for sending reports via email"""
    recipient_email = StringField('Recipient Email', validators=[DataRequired(), Email()], 
                                  render_kw={'placeholder': 'recipient@example.com'})
    report_type = SelectField('Report Type', choices=[
        ('payments', 'Payments Report'),
        ('schools', 'Schools Report'),
        ('students', 'Students Report'),
        ('parents', 'Parents/Users Report'),
        ('loans', 'Loans Report'),
        ('service_fees', 'Service Fees Report')
    ], validators=[DataRequired()])
    format = SelectField('Format', choices=[
        ('pdf', 'PDF'),
        ('csv', 'CSV')
    ], validators=[DataRequired()])
    subject = StringField('Email Subject', validators=[Optional(), Length(max=200)],
                         render_kw={'placeholder': 'Leave empty to use default subject'})
    message = TextAreaField('Email Message (Optional)', validators=[Optional()], 
                           render_kw={'rows': 4, 'placeholder': 'Optional custom message to include in the email'})
    submit = SubmitField('Send Report')

