"""
Report generation utilities for PDF and CSV exports
"""
import csv
import io
from datetime import datetime
from flask import render_template, current_app
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT


def generate_pdf_report(report_type, data, title="Report"):
    """
    Generate a PDF report
    
    Args:
        report_type: Type of report (payments, schools, students, parents, loans, service_fees)
        data: Dictionary containing report data
        title: Report title
    
    Returns:
        BytesIO buffer containing PDF data
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    
    # Container for the 'Flowable' objects
    elements = []
    
    # Define styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#003366'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    # Add title
    title = Paragraph(f"<b>{title}</b>", title_style)
    elements.append(title)
    elements.append(Spacer(1, 0.2*inch))
    
    # Add date
    date_style = ParagraphStyle(
        'DateStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.grey,
        alignment=TA_CENTER
    )
    date_text = Paragraph(f"Generated on: {datetime.now().strftime('%B %d, %Y %I:%M %p')}", date_style)
    elements.append(date_text)
    elements.append(Spacer(1, 0.3*inch))
    
    # Generate table based on report type
    if report_type == 'payments':
        table_data = generate_payments_table(data)
    elif report_type == 'schools':
        table_data = generate_schools_table(data)
    elif report_type == 'students':
        table_data = generate_students_table(data)
    elif report_type == 'parents':
        table_data = generate_parents_table(data)
    elif report_type == 'loans':
        table_data = generate_loans_table(data)
    elif report_type == 'service_fees':
        table_data = generate_service_fees_table(data)
    else:
        table_data = [['No data available']]
    
    # Create table
    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#003366')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#FFE135')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
    ]))
    
    elements.append(table)
    
    # Build PDF
    doc.build(elements)
    buffer.seek(0)
    return buffer


def generate_payments_table(data):
    """Generate table data for payments report"""
    payments = data.get('payments', [])
    table_data = [['Payment Ref', 'Loan Number', 'Amount (₦)', 'Method', 'Status', 'Date']]
    
    for payment in payments:
        loan_number = payment.loan.loan_number if payment.loan else 'N/A'
        table_data.append([
            payment.payment_reference,
            loan_number,
            f"{float(payment.amount):,.2f}",
            payment.payment_method or 'N/A',
            payment.status.title(),
            payment.payment_date.strftime('%Y-%m-%d') if payment.payment_date else 'N/A'
        ])
    
    if data.get('total_amount'):
        table_data.append(['', '', f"Total: ₦{float(data['total_amount']):,.2f}", '', '', ''])
    
    return table_data


def generate_schools_table(data):
    """Generate table data for schools report"""
    schools = data.get('schools', [])
    table_data = [['School Name', 'Address', 'Phone', 'Email', 'Status']]
    
    for school in schools:
        table_data.append([
            school.name,
            school.address or 'N/A',
            school.phone or 'N/A',
            school.email or 'N/A',
            'Active' if school.is_active else 'Inactive'
        ])
    
    return table_data


def generate_students_table(data):
    """Generate table data for students report"""
    students = data.get('students', [])
    table_data = [['Student Name', 'School', 'Class Level', 'Parent', 'Date Added']]
    
    for student in students:
        table_data.append([
            student.full_name,
            student.school.name if student.school else 'N/A',
            student.class_level or 'N/A',
            student.parent.full_name if student.parent else 'N/A',
            student.created_at.strftime('%Y-%m-%d') if student.created_at else 'N/A'
        ])
    
    return table_data


def generate_parents_table(data):
    """Generate table data for parents report"""
    parents = data.get('parents', [])
    table_data = [['Name', 'Email', 'Phone', 'Status', 'Date Joined']]
    
    for parent in parents:
        table_data.append([
            parent.full_name or 'N/A',
            parent.email,
            parent.phone or 'N/A',
            'Active' if parent.is_active else 'Inactive',
            parent.created_at.strftime('%Y-%m-%d') if parent.created_at else 'N/A'
        ])
    
    return table_data


def generate_loans_table(data):
    """Generate table data for loans report"""
    loans = data.get('loans', [])
    table_data = [['Loan Number', 'Student', 'Amount (₦)', 'Status', 'Installments', 'Date']]
    
    for loan in loans:
        table_data.append([
            loan.loan_number,
            loan.student.full_name if loan.student else 'N/A',
            f"{float(loan.loan_amount):,.2f}",
            loan.status.title(),
            f"{loan.installment_count} months",
            loan.created_at.strftime('%Y-%m-%d') if loan.created_at else 'N/A'
        ])
    
    return table_data


def generate_service_fees_table(data):
    """Generate table data for service fees report"""
    service_fees = data.get('service_fees', [])
    table_data = [['Transaction Ref', 'User', 'Amount (₦)', 'Status', 'Date']]
    
    for fee in service_fees:
        table_data.append([
            fee.transaction_reference or 'N/A',
            fee.user.full_name if fee.user else 'N/A',
            f"{float(fee.amount):,.2f}",
            fee.status.title(),
            fee.created_at.strftime('%Y-%m-%d') if fee.created_at else 'N/A'
        ])
    
    if data.get('total_amount'):
        table_data.append(['', '', f"Total: ₦{float(data['total_amount']):,.2f}", '', ''])
    
    return table_data


def generate_csv_report(report_type, data):
    """
    Generate a CSV report
    
    Args:
        report_type: Type of report (payments, schools, students, parents, loans, service_fees)
        data: Dictionary containing report data
    
    Returns:
        BytesIO buffer containing CSV data
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    
    # Generate CSV based on report type
    if report_type == 'payments':
        writer.writerow(['Payment Ref', 'Loan Number', 'Amount (₦)', 'Method', 'Status', 'Date'])
        for payment in data.get('payments', []):
            loan_number = payment.loan.loan_number if payment.loan else 'N/A'
            writer.writerow([
                payment.payment_reference,
                loan_number,
                f"{float(payment.amount):,.2f}",
                payment.payment_method or 'N/A',
                payment.status.title(),
                payment.payment_date.strftime('%Y-%m-%d') if payment.payment_date else 'N/A'
            ])
    
    elif report_type == 'schools':
        writer.writerow(['School Name', 'Address', 'Phone', 'Email', 'Status'])
        for school in data.get('schools', []):
            writer.writerow([
                school.name,
                school.address or 'N/A',
                school.phone or 'N/A',
                school.email or 'N/A',
                'Active' if school.is_active else 'Inactive'
            ])
    
    elif report_type == 'students':
        writer.writerow(['Student Name', 'School', 'Class Level', 'Parent', 'Date Added'])
        for student in data.get('students', []):
            writer.writerow([
                student.full_name,
                student.school.name if student.school else 'N/A',
                student.class_level or 'N/A',
                student.parent.full_name if student.parent else 'N/A',
                student.created_at.strftime('%Y-%m-%d') if student.created_at else 'N/A'
            ])
    
    elif report_type == 'parents':
        writer.writerow(['Name', 'Email', 'Phone', 'Status', 'Date Joined'])
        for parent in data.get('parents', []):
            writer.writerow([
                parent.full_name or 'N/A',
                parent.email,
                parent.phone or 'N/A',
                'Active' if parent.is_active else 'Inactive',
                parent.created_at.strftime('%Y-%m-%d') if parent.created_at else 'N/A'
            ])
    
    elif report_type == 'loans':
        writer.writerow(['Loan Number', 'Student', 'Amount (₦)', 'Status', 'Installments', 'Date'])
        for loan in data.get('loans', []):
            writer.writerow([
                loan.loan_number,
                loan.student.full_name if loan.student else 'N/A',
                f"{float(loan.loan_amount):,.2f}",
                loan.status.title(),
                f"{loan.installment_count} months",
                loan.created_at.strftime('%Y-%m-%d') if loan.created_at else 'N/A'
            ])
    
    elif report_type == 'service_fees':
        writer.writerow(['Transaction Ref', 'User', 'Amount (₦)', 'Status', 'Date'])
        for fee in data.get('service_fees', []):
            writer.writerow([
                fee.transaction_reference or 'N/A',
                fee.user.full_name if fee.user else 'N/A',
                f"{float(fee.amount):,.2f}",
                fee.status.title(),
                fee.created_at.strftime('%Y-%m-%d') if fee.created_at else 'N/A'
            ])
    
    # Convert StringIO to BytesIO
    csv_string = buffer.getvalue()
    buffer.close()
    csv_bytes = io.BytesIO(csv_string.encode('utf-8'))
    return csv_bytes

