"""Create the first administrator without shipping a default password."""
import getpass
from app import create_app
from app.extensions import db
from app.models import User

app = create_app()
with app.app_context():
    email = input("Admin email: ").strip().lower()
    name = input("Admin full name: ").strip()
    password = getpass.getpass("New password (12+ characters): ")
    confirm = getpass.getpass("Confirm password: ")
    if len(password) < 12 or password != confirm:
        raise SystemExit("Password must be at least 12 characters and both entries must match.")
    existing = User.query.filter_by(email=email).first()
    if existing:
        existing.role = "admin"
        existing.set_password(password)
        existing.is_active_account = True
        print("Existing account promoted to administrator and password reset.")
    else:
        user = User(full_name=name, email=email, role="admin")
        user.set_password(password)
        db.session.add(user)
        print("Administrator created.")
    db.session.commit()
