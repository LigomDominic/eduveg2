# Email Notification Configuration Guide

## Current Status

✅ **Email notification settings in database are configured:**
- Email Notifications: Enabled
- Send Welcome Email: Enabled
- Send Payment Confirmation: Enabled
- Send Loan Approval: Enabled
- From Name: EduVeg
- From Address: noreply@eduveg.com
- Reply To: support@eduveg.com

⚠️ **SMTP server settings need to be configured in `.env` file**

## Step 1: Configure SMTP Settings

Create a `.env` file in the project root (or copy from `.env.example`) and add your email configuration:

### For Gmail:

1. **Enable 2-Step Verification** on your Google account
2. **Generate an App Password:**
   - Go to: https://myaccount.google.com/apppasswords
   - Select "Mail" and "Other (Custom name)"
   - Enter "EduVeg" as the name
   - Copy the 16-character password

3. **Add to `.env` file:**
```env
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_16_character_app_password
MAIL_DEFAULT_SENDER=noreply@eduveg.com
MAIL_SUPPRESS_SEND=false
```

### For Other Email Providers:

**Outlook/Hotmail:**
```env
MAIL_SERVER=smtp-mail.outlook.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your_email@outlook.com
MAIL_PASSWORD=your_password
```

**Yahoo:**
```env
MAIL_SERVER=smtp.mail.yahoo.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your_email@yahoo.com
MAIL_PASSWORD=your_app_password
```

**Custom SMTP Server:**
```env
MAIL_SERVER=your_smtp_server.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your_email@domain.com
MAIL_PASSWORD=your_password
```

## Step 2: Customize Email Settings (Optional)

1. **Log in as admin** (admin@eduveg.com / admin123)
2. **Go to Settings page**
3. **Scroll to "Email Notification Settings" section**
4. **Configure:**
   - Enable/disable email notifications
   - Toggle individual notification types
   - Set custom "From Name" and "From Address"
   - Set "Reply-To" address
   - Customize email message bodies

## Step 3: Test Email Configuration

After configuring SMTP settings, restart the application and test:

1. **Register a new user** - Should receive welcome email
2. **Make a payment** - Should receive payment confirmation email
3. **Approve a loan** - Should receive loan approval email

## Troubleshooting

### Emails not sending?

1. **Check `.env` file exists** and has correct SMTP settings
2. **Verify MAIL_SUPPRESS_SEND is set to `false`**
3. **Check application logs** for email errors
4. **For Gmail:** Make sure you're using an App Password, not your regular password
5. **Check firewall/network** - Port 587 should be open

### Test email configuration:

Run the configuration checker:
```bash
python configure_email.py
```

### Disable email sending (for testing):

Set in `.env`:
```env
MAIL_SUPPRESS_SEND=true
```

This will log emails instead of sending them.

## Security Notes

- ⚠️ **Never commit `.env` file to version control**
- ⚠️ **Use App Passwords for Gmail, not your regular password**
- ⚠️ **Keep your `.env` file secure and private**
- ⚠️ **Change default admin password in production**

## Support

For issues with email configuration, check:
- Application logs for error messages
- SMTP server documentation
- Email provider's security settings

