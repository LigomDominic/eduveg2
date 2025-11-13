"""
Migration script to add school_admin_id column to schools table
Run this script once to update your database schema
"""
from app import app, db
from sqlalchemy import text

def migrate_database():
    """Add school_admin_id column to schools table"""
    with app.app_context():
        try:
            # Check if column already exists
            result = db.session.execute(text("PRAGMA table_info(schools)"))
            columns = [row[1] for row in result]
            
            if 'school_admin_id' not in columns:
                print("Adding school_admin_id column to schools table...")
                db.session.execute(text("ALTER TABLE schools ADD COLUMN school_admin_id INTEGER"))
                db.session.commit()
                print("Migration completed successfully!")
            else:
                print("Column school_admin_id already exists. No migration needed.")
            
            # Check if student_email and student_password_hash columns exist in students table
            result = db.session.execute(text("PRAGMA table_info(students)"))
            columns = [row[1] for row in result]
            
            if 'student_email' not in columns:
                print("Adding student_email column to students table...")
                db.session.execute(text("ALTER TABLE students ADD COLUMN student_email VARCHAR(120)"))
                db.session.commit()
                print("student_email column added successfully!")
            
            if 'student_password_hash' not in columns:
                print("Adding student_password_hash column to students table...")
                db.session.execute(text("ALTER TABLE students ADD COLUMN student_password_hash VARCHAR(255)"))
                db.session.commit()
                print("student_password_hash column added successfully!")
            
            # Make admission_number unique if not already
            try:
                db.session.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_students_admission_number ON students(admission_number)"))
                db.session.commit()
                print("Updated admission_number index")
            except Exception as e:
                print(f"Note: {e}")
            
            print("\nDatabase migration completed!")
            
        except Exception as e:
            db.session.rollback()
            print(f"Error during migration: {e}")
            print("\nIf the error persists, you may need to recreate the database.")
            print("To recreate: Delete eduveg.db and run python app.py again")

if __name__ == '__main__':
    migrate_database()

