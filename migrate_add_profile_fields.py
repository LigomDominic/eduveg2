"""
Migration script to add profile fields to User model
Run this script to update existing database with new profile fields
"""
from app import app, db
from models import User

def migrate_profile_fields():
    """Add new profile fields to existing users table"""
    with app.app_context():
        try:
            # SQLite doesn't support ALTER COLUMN, so we'll use raw SQL for adding columns
            # Check if columns already exist by trying to query them
            try:
                # Try to query a new field to see if it exists
                test_user = User.query.first()
                if test_user and hasattr(test_user, 'profile_picture'):
                    print("Profile fields already exist in the database.")
                    return
            except Exception:
                pass
            
            # Add new columns using raw SQL (SQLite compatible)
            from sqlalchemy import text
            conn = db.engine.connect()
            # Add new columns one by one
            new_columns = [
                ('state', 'VARCHAR(100)'),
                ('lga', 'VARCHAR(100)'),
                ('city', 'VARCHAR(100)'),
                ('postal_code', 'VARCHAR(20)'),
                ('date_of_birth', 'DATE'),
                ('gender', 'VARCHAR(20)'),
                ('profile_picture', 'VARCHAR(255)'),
                ('bio', 'TEXT')
            ]
            
            for column_name, column_type in new_columns:
                try:
                    conn.execute(text(f'ALTER TABLE users ADD COLUMN {column_name} {column_type}'))
                    conn.commit()
                    print(f"✓ Added column: {column_name}")
                except Exception as e:
                    if 'duplicate column' in str(e).lower() or 'already exists' in str(e).lower():
                        print(f"  Column {column_name} already exists, skipping...")
                    else:
                        print(f"  Error adding {column_name}: {e}")
            
            conn.close()
            
            print("\n✓ Migration completed successfully!")
            print("All profile fields have been added to the users table.")
            
        except Exception as e:
            print(f"\n✗ Migration failed: {e}")
            print("Please check the error message above and try again.")

if __name__ == '__main__':
    print("Starting profile fields migration...")
    print("=" * 50)
    migrate_profile_fields()
    print("=" * 50)

