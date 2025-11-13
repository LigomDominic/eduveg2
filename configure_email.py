"""
Email Configuration Script for EduVeg
This script helps configure email notification settings
"""
import os
from app import app
from extensions import db
from models import AppSettings

def configure_email_settings():
    """Configure email notification settings"""
    with app.app_context():
        settings = AppSettings.get_settings()
        
        print("=" * 60)
        print("EduVeg Email Notification Configuration")
        print("=" * 60)
        print()
        
        # Display current settings
        print("Current Email Notification Settings:")
        print(f"  ✓ Email Notifications Enabled: {settings.email_notifications_enabled}")
        print(f"  ✓ Send Welcome Email: {settings.email_send_welcome}")
        print(f"  ✓ Send Payment Confirmation: {settings.email_send_payment_confirmation}")
        print(f"  ✓ Send Loan Approval: {settings.email_send_loan_approval}")
        print(f"  ✓ From Name: {settings.email_from_name}")
        print(f"  ✓ From Address: {settings.email_from_address}")
        print(f"  ✓ Reply To: {settings.email_reply_to}")
        print()
        
        # Check environment variables
        print("SMTP Configuration (from .env file):")
        mail_server = os.environ.get('MAIL_SERVER', 'Not set')
        mail_port = os.environ.get('MAIL_PORT', 'Not set')
        mail_username = os.environ.get('MAIL_USERNAME', 'Not set')
        mail_password = '***' if os.environ.get('MAIL_PASSWORD') else 'Not set'
        mail_suppress = os.environ.get('MAIL_SUPPRESS_SEND', 'false')
        
        print(f"  • MAIL_SERVER: {mail_server}")
        print(f"  • MAIL_PORT: {mail_port}")
        print(f"  • MAIL_USERNAME: {mail_username}")
        print(f"  • MAIL_PASSWORD: {mail_password}")
        print(f"  • MAIL_SUPPRESS_SEND: {mail_suppress}")
        print()
        
        # Configuration status
        if mail_server == 'Not set' or mail_username == 'Not set':
            print("⚠ WARNING: SMTP settings are not configured!")
            print()
            print("To configure email notifications, add these to your .env file:")
            print()
            print("# Email Configuration (for notifications)")
            print("MAIL_SERVER=smtp.gmail.com")
            print("MAIL_PORT=587")
            print("MAIL_USE_TLS=true")
            print("MAIL_USERNAME=your_email@gmail.com")
            print("MAIL_PASSWORD=your_app_password")
            print("MAIL_DEFAULT_SENDER=noreply@eduveg.com")
            print("MAIL_SUPPRESS_SEND=false")
            print()
            print("Note for Gmail users:")
            print("  - Enable 2-Step Verification")
            print("  - Generate an App Password: https://support.google.com/accounts/answer/185833")
            print("  - Use the App Password (not your regular password)")
        else:
            print("✓ SMTP settings are configured!")
            if mail_suppress.lower() in ['true', '1', 'yes']:
                print("⚠ WARNING: MAIL_SUPPRESS_SEND is enabled - emails will NOT be sent!")
            else:
                print("✓ Email sending is enabled")
        
        print()
        print("=" * 60)
        print("To modify email notification settings:")
        print("  1. Log in as admin")
        print("  2. Go to Settings page")
        print("  3. Scroll to 'Email Notification Settings' section")
        print("  4. Configure your preferences and save")
        print("=" * 60)

if __name__ == '__main__':
    configure_email_settings()

