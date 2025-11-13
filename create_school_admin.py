"""
Create a school admin user and optionally assign to a school
"""
from app import app, db
from models import User, School
from werkzeug.security import generate_password_hash

def create_school_admin():
    """Create a school admin user"""
    with app.app_context():
        print("=" * 60)
        print("Create School Admin User")
        print("=" * 60)
        
        # Get email
        email = input("\nEnter email for school admin: ").strip()
        if not email:
            print("Email is required!")
            return
        
        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            print(f"\nUser with email '{email}' already exists!")
            choice = input("Do you want to convert this user to school admin? (y/n): ").strip().lower()
            if choice == 'y':
                existing_user.role = 'school_admin'
                db.session.commit()
                print(f"✓ User '{email}' has been converted to school admin!")
                
                # Ask if they want to assign to a school
                assign_to_school(existing_user)
                return
            else:
                print("Operation cancelled.")
                return
        
        # Get other details
        full_name = input("Enter full name: ").strip()
        if not full_name:
            print("Full name is required!")
            return
        
        phone = input("Enter phone number: ").strip()
        if not phone:
            print("Phone number is required!")
            return
        
        password = input("Enter password (min 6 characters): ").strip()
        if len(password) < 6:
            print("Password must be at least 6 characters!")
            return
        
        # Create user
        school_admin = User(
            email=email,
            full_name=full_name,
            phone=phone,
            role='school_admin',
            is_active=True
        )
        school_admin.set_password(password)
        
        db.session.add(school_admin)
        db.session.commit()
        
        print(f"\n✓ School admin user created successfully!")
        print(f"  Email: {email}")
        print(f"  Password: {password}")
        
        # Ask if they want to assign to a school
        assign_to_school(school_admin)

def assign_to_school(user):
    """Assign school admin to a school"""
    print("\n" + "=" * 60)
    print("Assign to School")
    print("=" * 60)
    
    # List all schools
    schools = School.query.order_by(School.name).all()
    if not schools:
        print("\nNo schools found in the database.")
        print("Please create a school first, then assign this admin to it.")
        return
    
    print("\nAvailable schools:")
    for i, school in enumerate(schools, 1):
        current_admin = school.school_admin.full_name if school.school_admin else "None"
        print(f"  {i}. {school.name} (Code: {school.school_code}) - Current Admin: {current_admin}")
    
    choice = input("\nEnter school number to assign (or press Enter to skip): ").strip()
    if not choice:
        print("Skipping school assignment. You can assign later from the admin panel.")
        return
    
    try:
        school_index = int(choice) - 1
        if 0 <= school_index < len(schools):
            selected_school = schools[school_index]
            selected_school.school_admin_id = user.id
            db.session.commit()
            print(f"\n✓ School admin assigned to: {selected_school.name}")
        else:
            print("Invalid school number!")
    except ValueError:
        print("Invalid input!")

def quick_create_school_admin():
    """Quick create with default values for testing"""
    with app.app_context():
        email = 'schooladmin@eduveg.com'
        password = 'admin123'
        
        existing = User.query.filter_by(email=email).first()
        if existing:
            print(f"User '{email}' already exists!")
            if existing.role != 'school_admin':
                existing.role = 'school_admin'
                db.session.commit()
                print(f"✓ User converted to school admin!")
            else:
                print("User is already a school admin!")
        else:
            school_admin = User(
                email=email,
                full_name='School Administrator',
                phone='+2348000000001',
                role='school_admin',
                is_active=True
            )
            school_admin.set_password(password)
            db.session.add(school_admin)
            db.session.commit()
            print(f"✓ School admin created!")
            print(f"  Email: {email}")
            print(f"  Password: {password}")
        
        # List schools for assignment
        schools = School.query.order_by(School.name).all()
        if schools:
            print(f"\nAvailable schools: {len(schools)}")
            for school in schools:
                print(f"  - {school.name} (Code: {school.school_code})")
            print("\nTo assign this admin to a school:")
            print("1. Login as admin (admin@eduveg.com)")
            print("2. Go to Schools section")
            print("3. View a school and assign the admin")

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--quick':
        quick_create_school_admin()
    else:
        create_school_admin()

