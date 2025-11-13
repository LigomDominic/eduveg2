"""
Migration script to create the application settings table and seed defaults.
"""
from app import app, db
from models import AppSettings
from sqlalchemy import inspect, text


def migrate_app_settings():
    """Create the app_settings table if missing and ensure a default settings row."""
    with app.app_context():
        inspector = inspect(db.engine)
        tables = inspector.get_table_names()

        if 'app_settings' not in tables:
            print('Creating app_settings table...')
            AppSettings.__table__.create(db.engine)
            print('✓ app_settings table created.')
        else:
            print('app_settings table already exists.')
            columns = [col['name'] for col in inspector.get_columns('app_settings')]
            new_columns = [
                ('service_fee_amount', 'NUMERIC(10, 2)'),
                ('default_interest_rate', 'NUMERIC(5, 2)'),
                ('landing_hero_title', 'VARCHAR(200)'),
                ('landing_hero_subtitle', 'TEXT'),
                ('landing_primary_cta_label', 'VARCHAR(120)'),
                ('landing_primary_cta_url', 'VARCHAR(255)'),
                ('landing_secondary_cta_label', 'VARCHAR(120)'),
                ('landing_secondary_cta_url', 'VARCHAR(255)'),
                ('landing_support_email', 'VARCHAR(120)'),
                ('landing_support_phone', 'VARCHAR(50)'),
                ('landing_feature_parent_title', 'VARCHAR(150)'),
                ('landing_feature_parent_text', 'TEXT'),
                ('landing_feature_school_title', 'VARCHAR(150)'),
                ('landing_feature_school_text', 'TEXT'),
                ('landing_feature_finance_title', 'VARCHAR(150)'),
                ('landing_feature_finance_text', 'TEXT'),
                ('landing_clients_intro', 'TEXT'),
                ('landing_clients_parent_text', 'TEXT'),
                ('landing_clients_school_text', 'TEXT'),
                ('landing_clients_finance_text', 'TEXT'),
                ('landing_capability_one_text', 'TEXT'),
                ('landing_capability_two_text', 'TEXT'),
                ('landing_capability_three_text', 'TEXT'),
                ('landing_contact_headline', 'VARCHAR(200)'),
                ('landing_contact_subheadline', 'TEXT'),
                ('landing_hero_image', 'VARCHAR(255)')
            ]
            for column_name, column_type in new_columns:
                if column_name not in columns:
                    try:
                        db.session.execute(text(f'ALTER TABLE app_settings ADD COLUMN {column_name} {column_type}'))
                        db.session.commit()
                        print(f'✓ Added column {column_name}')
                    except Exception as exc:
                        db.session.rollback()
                        print(f'! Failed to add column {column_name}: {exc}')

        # Ensure a settings row exists
        settings = AppSettings.get_settings()
        print('✓ Default application settings available.')
        print('- Parent can view loans:', settings.parent_can_view_loans)
        print('- Parent can apply for loans:', settings.parent_can_apply_loans)
        print('- Parent can manage students:', settings.parent_can_manage_students)
        print('- Parent can view payments:', settings.parent_can_view_payments)
        print('- Parent can pay service fee:', settings.parent_can_pay_service_fee)
        print('- School admin can view loans:', settings.school_admin_can_view_loans)
        print('- School admin can view students:', settings.school_admin_can_view_students)
        print('- School admin can manage school:', settings.school_admin_can_manage_school)
        service_fee_amount = float(settings.service_fee_amount or 0)
        default_interest_rate = float(settings.default_interest_rate or 0)
        print(f'- Service fee amount: ₦{service_fee_amount:,.2f}')
        print(f'- Default interest rate: {default_interest_rate:.2f}%')


if __name__ == '__main__':
    migrate_app_settings()
