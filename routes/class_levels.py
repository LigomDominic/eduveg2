"""Class level management routes"""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from sqlalchemy import func

from extensions import db
from models import ClassLevel, Student
from forms import ClassLevelForm


class_levels_bp = Blueprint('class_levels', __name__)


@class_levels_bp.before_request
@login_required
def admin_required():
    if current_user.role != 'admin':
        flash('Access denied. Administrators only.', 'error')
        return redirect(url_for('dashboard.index'))


@class_levels_bp.route('/', methods=['GET', 'POST'])
def index():
    form = ClassLevelForm()
    class_levels = ClassLevel.query.order_by(ClassLevel.display_order, ClassLevel.name).all()

    if form.validate_on_submit():
        existing = ClassLevel.query.filter(func.lower(ClassLevel.name) == func.lower(form.name.data.strip())).first()
        if existing:
            flash('A class level with that name already exists.', 'warning')
        else:
            max_order = db.session.query(func.coalesce(func.max(ClassLevel.display_order), 0)).scalar()
            class_level = ClassLevel(
                name=form.name.data.strip(),
                category=form.category.data.strip() if form.category.data else None,
                description=form.description.data.strip() if form.description.data else None,
                display_order=max_order + 1,
                is_active=True
            )
            db.session.add(class_level)
            db.session.commit()
            flash('Class level added successfully.', 'success')
            return redirect(url_for('class_levels.index'))

    return render_template('class_levels/index.html', form=form, class_levels=class_levels)


@class_levels_bp.route('/<int:level_id>/edit', methods=['GET', 'POST'])
def edit(level_id):
    class_level = ClassLevel.query.get_or_404(level_id)
    form = ClassLevelForm(obj=class_level)

    if form.validate_on_submit():
        new_name = form.name.data.strip()
        existing = (ClassLevel.query
                    .filter(func.lower(ClassLevel.name) == func.lower(new_name), ClassLevel.id != class_level.id)
                    .first())
        if existing:
            flash('Another class level already uses that name.', 'warning')
        else:
            old_name = class_level.name
            class_level.name = new_name
            class_level.category = form.category.data.strip() if form.category.data else None
            class_level.description = form.description.data.strip() if form.description.data else None
            db.session.commit()

            if old_name != new_name:
                Student.query.filter_by(class_level=old_name).update({'class_level': new_name})
                db.session.commit()

            flash('Class level updated successfully.', 'success')
            return redirect(url_for('class_levels.index'))

    return render_template('class_levels/edit.html', form=form, class_level=class_level)


@class_levels_bp.route('/<int:level_id>/delete', methods=['POST'])
def delete(level_id):
    class_level = ClassLevel.query.get_or_404(level_id)
    student_count = Student.query.filter_by(class_level=class_level.name).count()
    if student_count > 0:
        flash('Cannot delete this class level because it is in use by existing students.', 'error')
        return redirect(url_for('class_levels.index'))

    db.session.delete(class_level)
    db.session.commit()
    flash('Class level deleted successfully.', 'success')
    return redirect(url_for('class_levels.index'))


@class_levels_bp.route('/<int:level_id>/toggle', methods=['POST'])
def toggle(level_id):
    class_level = ClassLevel.query.get_or_404(level_id)
    class_level.is_active = not class_level.is_active
    db.session.commit()
    status = 'activated' if class_level.is_active else 'deactivated'
    flash(f'Class level {status}.', 'success')
    return redirect(url_for('class_levels.index'))
