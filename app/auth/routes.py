
import secrets
import re

from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash

from app.services.database import get_db
from app.services.audit import audit_event

auth_bp = Blueprint("auth", __name__)


def issue_csrf_token():
    token = secrets.token_urlsafe(32)
    session["_csrf_token"] = token
    return token


@auth_bp.get("/csrf")
def csrf_token():
    return jsonify({"csrf_token": issue_csrf_token()}), 200


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}

    name = str(data.get("full_name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    role = str(data.get("role", "patient")).strip().lower()

    specialization = str(data.get("specialization", "")).strip()
    license_number = str(data.get("license_number", "")).strip()

    if (
        not name
        or len(name) > 100
        or not email
        or len(email) > 254
        or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
        or len(password) < 10
        or len(password) > 128
    ):
        return jsonify({
            "error": "Provide a valid name/email and a password of 10-128 characters"
        }), 400

    if len(specialization) > 200 or len(license_number) > 100:
        return jsonify({
            "error": "Specialization or license number is too long"
        }), 400

    if role not in {"patient", "doctor"}:
        return jsonify({"error": "Invalid registration role"}), 400

    db = get_db()

    try:
        cursor = db.execute(
            """
            INSERT INTO users
                (full_name, email, password_hash, role, account_status)
            VALUES (?, ?, ?, ?, 'pending')
            """,
            (
                name,
                email,
                generate_password_hash(password),
                role
            )
        )

        user_id = cursor.lastrowid

        if role == "patient":
            db.execute(
                """
                INSERT INTO patient_profiles (user_id)
                VALUES (?)
                """,
                (user_id,)
            )
        else:
            db.execute(
                """
                INSERT INTO doctor_profiles
                    (user_id, specialization, license_number, approval_status)
                VALUES (?, ?, ?, 'pending')
                """,
                (user_id, specialization, license_number)
            )

        db.commit()
        audit_event(
            "account_registered",
            actor_id=user_id,
            target_id=user_id,
            target_type="user"
        )
        db.commit()

        return jsonify({
            "message": "Registration submitted. Please wait for Super Admin approval.",
            "user_id": user_id,
            "role": role,
            "account_status": "pending"
        }), 201

    except Exception:
        db.rollback()
        return jsonify({
            "error": "Registration failed. This email may already be registered."
        }), 409


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    user = get_db().execute(
        """
        SELECT id, full_name, email, password_hash, role, account_status
        FROM users
        WHERE email = ?
        """,
        (email,)
    ).fetchone()

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password"}), 401

    if user["account_status"] == "pending":
        return jsonify({
            "error": "Your account is waiting for Super Admin approval."
        }), 403

    if user["account_status"] != "active":
        return jsonify({
            "error": "Your account is rejected or suspended. Please contact the administrator."
        }), 403

    if user["role"] == "doctor":
        doctor = get_db().execute(
            """
            SELECT approval_status
            FROM doctor_profiles
            WHERE user_id = ?
            """,
            (user["id"],)
        ).fetchone()

        if not doctor or doctor["approval_status"] != "approved":
            return jsonify({
                "error": "Doctor approval is still pending."
            }), 403

    session.clear()
    session["user_id"] = user["id"]
    session["role"] = user["role"]
    session.permanent = True
    csrf_token = issue_csrf_token()
    audit_event(
        "user_login",
        actor_id=user["id"],
        target_id=user["id"],
        target_type="user"
    )
    db = get_db()
    db.commit()

    return jsonify({
        "message": "Login successful",
        "csrf_token": csrf_token,
        "user": {
            "id": user["id"],
            "full_name": user["full_name"],
            "email": user["email"],
            "role": user["role"]
        }
    }), 200


@auth_bp.post("/logout")
def logout():
    audit_event("user_logout", target_type="user")
    get_db().commit()
    session.clear()
    return jsonify({
        "message": "Logged out successfully",
        "csrf_token": issue_csrf_token()
    }), 200


@auth_bp.get("/me")
def current_user():
    if "user_id" not in session:
        return jsonify({"error": "Authentication required"}), 401

    user = get_db().execute(
        """
        SELECT id, full_name, email, role, account_status
        FROM users
        WHERE id = ?
        """,
        (session["user_id"],)
    ).fetchone()

    if not user or user["account_status"] != "active":
        session.clear()
        return jsonify({"error": "Account is not active"}), 401

    return jsonify(dict(user)), 200
