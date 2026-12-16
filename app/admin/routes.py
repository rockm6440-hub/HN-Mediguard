
from flask import Blueprint, request, jsonify, session

from app.services.database import get_db

admin_bp = Blueprint("admin", __name__)



def require_admin():
    if session.get("role") != "admin":
        return False

    user_id = session.get("user_id")
    if not user_id:
        return False

    admin = get_db().execute("""
        SELECT id
        FROM users
        WHERE id = ?
          AND role = 'admin'
          AND account_status = 'active'
    """, (user_id,)).fetchone()

    return admin is not None



@admin_bp.get("/doctors/pending")
def pending_doctors():
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403

    rows = get_db().execute("""
        SELECT u.id, u.full_name, u.email, u.created_at,
               d.specialization, d.license_number
        FROM users u
        JOIN doctor_profiles d ON d.user_id = u.id
        WHERE u.account_status = 'pending'
          AND d.approval_status = 'pending'
        ORDER BY u.created_at
    """).fetchall()

    return jsonify([dict(row) for row in rows])


@admin_bp.get("/patients/pending")
def pending_patients():
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403

    rows = get_db().execute("""
        SELECT u.id, u.full_name, u.email, u.created_at
        FROM users u
        WHERE u.role = 'patient'
          AND u.account_status = 'pending'
        ORDER BY u.created_at
    """).fetchall()

    return jsonify([dict(row) for row in rows])


@admin_bp.post("/doctors/<int:doctor_id>/decision")
def decide_doctor(doctor_id):
    return process_decision(doctor_id, "doctor")


@admin_bp.post("/patients/<int:patient_id>/decision")
def decide_patient(patient_id):
    return process_decision(patient_id, "patient")


def process_decision(user_id, role):
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403

    decision = (request.get_json(silent=True) or {}).get("decision")

    if decision not in {"approved", "rejected"}:
        return jsonify({
            "error": "Decision must be approved or rejected"
        }), 400

    db = get_db()

    user = db.execute("""
        SELECT id, account_status
        FROM users
        WHERE id = ? AND role = ?
    """, (user_id, role)).fetchone()

    if not user:
        return jsonify({"error": f"{role.title()} not found"}), 404

    if user["account_status"] != "pending":
        return jsonify({
            "error": "This account has already been processed"
        }), 409

    new_status = "active" if decision == "approved" else "suspended"

    try:
        if role == "doctor":
            db.execute("""
                UPDATE doctor_profiles
                SET approval_status = ?
                WHERE user_id = ?
            """, (decision, user_id))

        db.execute("""
            UPDATE users
            SET account_status = ?
            WHERE id = ?
        """, (new_status, user_id))

        db.execute("""
            INSERT INTO audit_logs (actor_id, action, target_id)
            VALUES (?, ?, ?)
        """, (
            session["user_id"],
            f"{role}_{decision}",
            user_id
        ))

        db.commit()

        return jsonify({
            "message": f"{role.title()} {decision} successfully",
            "user_id": user_id,
            "account_status": new_status
        }), 200

    except Exception:
        db.rollback()
        return jsonify({"error": "Could not save approval decision"}), 500


@admin_bp.get("/doctors")
def doctors():
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403

    rows = get_db().execute("""
        SELECT u.id, u.full_name, u.email,
               u.account_status, d.specialization,
               d.license_number, d.approval_status
        FROM users u
        JOIN doctor_profiles d ON d.user_id = u.id
        ORDER BY u.full_name
    """).fetchall()

    return jsonify([dict(row) for row in rows])


@admin_bp.get("/patients")
def patients():
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403

    rows = get_db().execute("""
        SELECT id, full_name, email, account_status
        FROM users
        WHERE role = 'patient'
        ORDER BY full_name
    """).fetchall()

    return jsonify([dict(row) for row in rows])


@admin_bp.post("/assignments")
def assign_patient():
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403

    data = request.get_json(silent=True) or {}

    try:
        doctor_id = int(data.get("doctor_id"))
        patient_id = int(data.get("patient_id"))
    except (TypeError, ValueError):
        return jsonify({
            "error": "Valid doctor_id and patient_id are required"
        }), 400

    db = get_db()

    doctor = db.execute("""
        SELECT u.id
        FROM users u
        JOIN doctor_profiles d ON d.user_id = u.id
        WHERE u.id = ?
          AND u.role = 'doctor'
          AND u.account_status = 'active'
          AND d.approval_status = 'approved'
    """, (doctor_id,)).fetchone()

    patient = db.execute("""
        SELECT id
        FROM users
        WHERE id = ?
          AND role = 'patient'
          AND account_status = 'active'
    """, (patient_id,)).fetchone()

    if not doctor or not patient:
        return jsonify({
            "error": "An approved doctor and an active patient are required"
        }), 400

    try:
        db.execute("""
            INSERT INTO doctor_patient_assignments
                (doctor_id, patient_id)
            VALUES (?, ?)
        """, (doctor_id, patient_id))

        db.execute("""
            INSERT INTO audit_logs (actor_id, action, target_id)
            VALUES (?, 'patient_assigned', ?)
        """, (session["user_id"], patient_id))

        db.commit()

        return jsonify({
            "message": "Patient assigned successfully"
        }), 201

    except Exception:
        db.rollback()
        return jsonify({
            "error": "Assignment already exists or could not be saved"
        }), 409


@admin_bp.get("/assignments")
def list_assignments():
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403

    rows = get_db().execute("""
        SELECT a.id, a.doctor_id, a.patient_id, a.created_at,
               d.full_name AS doctor_name,
               p.full_name AS patient_name
        FROM doctor_patient_assignments a
        JOIN users d ON d.id = a.doctor_id
        JOIN users p ON p.id = a.patient_id
        ORDER BY a.created_at DESC
    """).fetchall()

    return jsonify([dict(row) for row in rows])
