"""Application settings routes"""
import os
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from extensions import db
from models import AppSettings
from forms import SettingsForm
from werkzeug.utils import secure_filename


settings_bp = Blueprint('settings', __name__)


@settings_bp.before_request
@login_required
def restrict_to_admins():
    """Ensure only administrators can access settings routes."""
    if current_user.role != 'admin':
        flash('Access denied. Administrators only.', 'error')
        return redirect(url_for('dashboard.index'))


@settings_bp.route('/', methods=['GET', 'POST'])
def index():
    """Display and update application settings."""
    settings = AppSettings.get_settings()
    form = SettingsForm(obj=settings)

    if form.validate_on_submit():
        hero_file = form.landing_hero_image.data
        existing_image_path = settings.landing_hero_image
        form.populate_obj(settings)
        # Restore existing hero image path unless a new file is uploaded
        settings.landing_hero_image = existing_image_path

        if hero_file and getattr(hero_file, 'filename', ''):
            filename = secure_filename(hero_file.filename)
            if filename:
                name, ext = os.path.splitext(filename)
                timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
                final_filename = f'landing_hero_{timestamp}{ext.lower()}'
                upload_root = os.path.join(current_app.config['UPLOAD_FOLDER'], 'landing')
                os.makedirs(upload_root, exist_ok=True)
                file_path = os.path.join(upload_root, final_filename)
                hero_file.save(file_path)

                # Delete old hero image if present
                if existing_image_path:
                    old_path = os.path.join(current_app.static_folder, existing_image_path)
                    if os.path.exists(old_path):
                        try:
                            os.remove(old_path)
                        except OSError:
                            pass

                relative_path = os.path.join('uploads', 'landing', final_filename).replace('\\', '/')
                settings.landing_hero_image = relative_path

        db.session.commit()
        flash('Application settings updated successfully.', 'success')
        return redirect(url_for('settings.index'))

    return render_template('settings/index.html', form=form, settings=settings)
