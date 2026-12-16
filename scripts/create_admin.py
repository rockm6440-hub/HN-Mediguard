from getpass import getpass
from werkzeug.security import generate_password_hash
from app import create_app
from app.services.database import get_db

app = create_app()

with app.app_context():
    name = input("Admin full name: ").strip()
    email = input("Admin email: ").strip().lower()
    password = getpass("Admin password (minimum 12 characters): ")
    confirm = getpass("Confirm password: ")

    if not name or "@" not in email:
        raise SystemExit("Enter a valid name and email.")

    if len(password) < 12 or password != confirm:
        raise SystemExit("Passwords must match and contain at least 12 characters.")

    db = get_db()

    if db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone():
        raise SystemExit("This email is already registered.")

    db.execute("""
        INSERT INTO users (full_name, email, password_hash, role, account_status)
        VALUES (?, ?, ?, 'admin', 'active')
    """, (name, email, generate_password_hash(password)))

    db.commit()
    print("Super Admin account created successfully.")
