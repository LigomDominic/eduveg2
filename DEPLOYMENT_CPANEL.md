# cPanel Deployment Guide for EduVeg

This guide will walk you through deploying the EduVeg Flask application on a cPanel hosting environment.

## Prerequisites

- cPanel hosting account with Python support
- SSH access (recommended) or cPanel File Manager
- Domain or subdomain configured
- Python 3.7+ support on your hosting

## Step 1: Prepare Your Application Files

### 1.1 Upload Files to cPanel

1. **Via cPanel File Manager:**
   - Log into cPanel
   - Navigate to `public_html` or your domain's root directory
   - Create a folder for your app (e.g., `eduveg` or use the root)
   - Upload all application files

2. **Via FTP/SFTP (Recommended):**
   - Use an FTP client (FileZilla, WinSCP, etc.)
   - Connect to your cPanel hosting
   - Upload all files to your domain's directory

### 1.2 Recommended Directory Structure

```
public_html/
├── eduveg/              # Your application folder
│   ├── app.py
│   ├── models.py
│   ├── forms.py
│   ├── utils.py
│   ├── routes/
│   ├── templates/
│   ├── static/
│   ├── instance/
│   ├── migrations/
│   ├── requirements.txt
│   ├── .env
│   └── passenger_wsgi.py  # WSGI entry point
├── .htaccess            # Apache configuration
└── logs/                # Application logs
```

## Step 2: Set Up Python Environment

### 2.1 Create Virtual Environment (via SSH)

```bash
# SSH into your cPanel account
ssh username@yourdomain.com

# Navigate to your application directory
cd public_html/eduveg

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### 2.2 Alternative: Using cPanel Python App

1. In cPanel, go to **Software** → **Setup Python App**
2. Click **Create Application**
3. Configure:
   - **Python Version:** 3.9 or higher
   - **Application Root:** `public_html/eduveg`
   - **Application URL:** Your domain or subdomain
   - **Application Startup File:** `passenger_wsgi.py`
   - **Application Entry Point:** `application`
4. Click **Create**

## Step 3: Create WSGI Entry Point

Create a file named `passenger_wsgi.py` in your application root:

```python
import sys
import os

# Add your application directory to the Python path
sys.path.insert(0, os.path.dirname(__file__))

# Activate virtual environment if using one
activate_this = os.path.join(os.path.dirname(__file__), 'venv/bin/activate_this.py')
if os.path.exists(activate_this):
    exec(open(activate_this).read(), {'__file__': activate_this})

# Import your application
from app import app as application

if __name__ == "__main__":
    application.run()
```

## Step 4: Configure Environment Variables

### 4.1 Create .env File

Create a `.env` file in your application root with your production settings:

```env
# Flask Configuration
SECRET_KEY=your-very-secure-secret-key-here-change-this
FLASK_ENV=production
FLASK_DEBUG=False

# Database Configuration
DATABASE_URL=sqlite:///instance/eduveg.db

# Flutterwave Payment Gateway Configuration
FLUTTERWAVE_PUBLIC_KEY=your_production_public_key
FLUTTERWAVE_SECRET_KEY=your_production_secret_key
FLUTTERWAVE_ENCRYPTION_KEY=your_production_encryption_key
FLUTTERWAVE_ENVIRONMENT=live

# Email Configuration
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_app_password
MAIL_DEFAULT_SENDER=noreply@yourdomain.com
MAIL_SUPPRESS_SEND=false
```

**Important Security Notes:**
- Generate a strong `SECRET_KEY` (use: `python -c "import secrets; print(secrets.token_hex(32))"`)
- Never commit `.env` file to version control
- Use production Flutterwave keys (not sandbox)
- Use a secure email password (App Password for Gmail)

### 4.2 Set File Permissions

```bash
# Make .env readable only by owner
chmod 600 .env

# Make instance directory writable
chmod 755 instance
chmod 666 instance/eduveg.db  # If database exists
```

## Step 5: Configure Apache (.htaccess)

Create or update `.htaccess` in your application root:

```apache
# Enable Passenger (if using cPanel Python App)
PassengerEnabled On
PassengerAppRoot /home/username/public_html/eduveg
PassengerBaseURI /
PassengerPython /home/username/virtualenv/public_html/eduveg/3.9/bin/python

# Or if using mod_wsgi
# WSGIScriptAlias / /home/username/public_html/eduveg/passenger_wsgi.py
# WSGIPythonPath /home/username/public_html/eduveg

# Security Headers
<IfModule mod_headers.c>
    Header set X-Content-Type-Options "nosniff"
    Header set X-Frame-Options "SAMEORIGIN"
    Header set X-XSS-Protection "1; mode=block"
</IfModule>

# Prevent access to sensitive files
<FilesMatch "^\.">
    Order allow,deny
    Deny from all
</FilesMatch>

<FilesMatch "\.(env|pyc|py|log|db)$">
    Order allow,deny
    Deny from all
</FilesMatch>

# Redirect to HTTPS (if SSL is configured)
RewriteEngine On
RewriteCond %{HTTPS} off
RewriteRule ^(.*)$ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]
```

## Step 6: Database Setup

### 6.1 Initialize Database

Via SSH:

```bash
cd public_html/eduveg
source venv/bin/activate  # If using venv
python3 -c "from app import app, db; app.app_context().push(); db.create_all()"
```

Or run migrations if you have them:

```bash
python3 migrate_add_profile_fields.py
python3 migrate_app_settings.py
python3 migrate_create_class_levels.py
python3 migrate_add_loan_kyc_fields.py
python3 migrate_add_email_settings.py
python3 migrate_add_email_message_bodies.py
```

### 6.2 Create Admin User

```bash
python3 -c "
from app import app, db
from models import User
app.app_context().push()
admin = User(
    email='admin@yourdomain.com',
    full_name='Admin User',
    phone='+2348000000000',
    role='admin',
    is_active=True
)
admin.set_password('your_secure_password')
db.session.add(admin)
db.session.commit()
print('Admin user created!')
"
```

## Step 7: Static Files Configuration

### 7.1 Update app.py for Production

Ensure your `app.py` has proper static file configuration:

```python
# In app.py, make sure you have:
app = Flask(__name__, 
            static_folder='static',
            static_url_path='/static',
            instance_path=os.path.join(os.path.dirname(__file__), 'instance'))
```

### 7.2 Set Permissions

```bash
chmod -R 755 static/
chmod -R 755 templates/
chmod -R 755 instance/
```

## Step 8: Configure Domain/Subdomain

1. In cPanel, go to **Domains** → **Subdomains** (or use main domain)
2. Create subdomain (e.g., `app.yourdomain.com`) or use main domain
3. Point it to your application directory
4. Enable SSL certificate (Let's Encrypt is free)

## Step 9: Test Your Application

1. Visit your domain/subdomain in a browser
2. Check for errors in:
   - cPanel Error Logs
   - Application logs (if configured)
   - Browser console

### Common Issues and Solutions

**Issue: 500 Internal Server Error**
- Check `.htaccess` configuration
- Verify Python path in Passenger configuration
- Check file permissions
- Review error logs in cPanel

**Issue: Module Not Found**
- Ensure all dependencies are installed in virtual environment
- Check Python path in WSGI configuration
- Verify `requirements.txt` is complete

**Issue: Database Errors**
- Check database file permissions
- Ensure `instance/` directory is writable
- Verify database path in `.env`

**Issue: Static Files Not Loading**
- Check `static_url_path` in Flask app
- Verify static folder permissions
- Check `.htaccess` for static file rules

## Step 10: Production Checklist

- [ ] All environment variables set in `.env`
- [ ] `SECRET_KEY` is strong and unique
- [ ] Database initialized and migrated
- [ ] Admin user created
- [ ] SSL certificate installed
- [ ] Flutterwave production keys configured
- [ ] Email configuration tested
- [ ] File permissions set correctly
- [ ] `.env` file not accessible via web
- [ ] Error logging configured
- [ ] Backup strategy in place

## Step 11: Maintenance and Updates

### Regular Backups

```bash
# Backup database
cp instance/eduveg.db backups/eduveg_$(date +%Y%m%d).db

# Backup application files
tar -czf backups/app_$(date +%Y%m%d).tar.gz .
```

### Updating Application

1. Upload new files via FTP
2. SSH into server
3. Activate virtual environment
4. Install new dependencies: `pip install -r requirements.txt`
5. Run migrations if needed
6. Restart application (via cPanel Python App or touch `passenger_wsgi.py`)

## Additional Security Recommendations

1. **Use .htaccess to block sensitive files:**
   ```apache
   <FilesMatch "\.(env|pyc|log|db)$">
       Order allow,deny
       Deny from all
   </FilesMatch>
   ```

2. **Enable firewall rules in cPanel**

3. **Regular security updates:**
   ```bash
   pip install --upgrade -r requirements.txt
   ```

4. **Monitor error logs regularly**

5. **Set up automated backups**

## Support and Troubleshooting

- Check cPanel Error Logs: **Metrics** → **Errors**
- Check Application Logs: Look in your application directory
- Contact your hosting provider for cPanel-specific issues
- Review Flask documentation for deployment best practices

## Notes

- Some cPanel hosts may have specific requirements or limitations
- Always test in a staging environment first
- Keep your dependencies updated for security
- Monitor your application's performance and resource usage

