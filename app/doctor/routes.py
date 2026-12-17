
import json

from pathlib import Path

from flask import Blueprint, request, jsonify, session, current_app, send_file

from app.services.database import get_db

doctor_bp = Blueprint("doctor", __name__)


def require_doctor():
    doctor_id = session.get("user_id")

    if session.get("role") != "doctor" or not doctor_id:
        return False

    doctor = get_db().execute("""
        SELECT u.id
        FROM users u
        JOIN doctor_profiles d ON d.user_id = u.id
        WHERE u.id = ?
          AND u.role = 'doctor'
          AND u.account_status = 'active'
          AND d.approval_status = 'approved'
    """, (doctor_id,)).fetchone()

    return doctor is not None


def assigned_patient(patient_id):
    return get_db().execute("""
        SELECT 1
        FROM doctor_patient_assignments
        WHERE doctor_id = ? AND patient_id = ?
    """, (session.get("user_id"), patient_id)).fetchone() is not None


def parse_json(value, fallback):
    try:
        return json.loads(value) if value else fallback
    except (ValueError, TypeError):
        return fallback


@doctor_bp.get("/dashboard")
def dashboard():
    if not require_doctor():
        return jsonify({"error": "Approved doctor access required"}), 403

    db = get_db()
    doctor_id = session["user_id"]

    patients = db.execute("""
        SELECT COUNT(*) AS total
        FROM doctor_patient_assignments
        WHERE doctor_id = ?
    """, (doctor_id,)).fetchone()["total"]

    records = db.execute("""
        SELECT COUNT(*) AS total
        FROM medical_records r
        JOIN doctor_patient_assignments a
          ON a.patient_id = r.patient_id
        WHERE a.doctor_id = ?
    """, (doctor_id,)).fetchone()["total"]

    pending_reviews = db.execute("""
        SELECT COUNT(*) AS total
        FROM medical_records r
        JOIN doctor_patient_assignments a
          ON a.patient_id = r.patient_id
        WHERE a.doctor_id = ?
          AND r.review_status = 'pending'
    """, (doctor_id,)).fetchone()["total"]

    assessments = db.execute("""
        SELECT COUNT(*) AS total
        FROM medication_assessments m
        JOIN doctor_patient_assignments a
          ON a.patient_id = m.patient_id
        WHERE a.doctor_id = ?
    """, (doctor_id,)).fetchone()["total"]

    return jsonify({
        "assigned_patients": patients,
        "medical_records": records,
        "pending_reviews": pending_reviews,
        "medication_assessments": assessments
    })


@doctor_bp.get("/patients")
def assigned_patients():
    if not require_doctor():
        return jsonify({"error": "Approved doctor access required"}), 403

    rows = get_db().execute("""
        SELECT u.id, u.full_name, u.email,
               p.date_of_birth, p.allergies
        FROM doctor_patient_assignments a
        JOIN users u ON u.id = a.patient_id
        JOIN patient_profiles p ON p.user_id = u.id
        WHERE a.doctor_id = ?
          AND u.account_status = 'active'
        ORDER BY u.full_name
    """, (session["user_id"],)).fetchall()

    return jsonify([dict(row) for row in rows])


@doctor_bp.get("/patients/<int:patient_id>")
def patient_details(patient_id):
    if not require_doctor():
        return jsonify({"error": "Approved doctor access required"}), 403

    if not assigned_patient(patient_id):
        return jsonify({"error": "Patient not assigned to this doctor"}), 403

    row = get_db().execute("""
        SELECT u.id, u.full_name, u.email,
               p.date_of_birth, p.allergies, p.medical_history
        FROM users u
        JOIN patient_profiles p ON p.user_id = u.id
        WHERE u.id = ? AND u.role = 'patient'
    """, (patient_id,)).fetchone()

    if not row:
        return jsonify({"error": "Patient not found"}), 404

    return jsonify(dict(row))


@doctor_bp.get("/patients/<int:patient_id>/records")
def patient_records(patient_id):
    if not require_doctor():
        return jsonify({"error": "Approved doctor access required"}), 403

    if not assigned_patient(patient_id):
        return jsonify({"error": "Patient not assigned to this doctor"}), 403

    rows = get_db().execute("""
        SELECT id, record_type, filename,
               review_status, created_at,
               (storage_name IS NOT NULL) AS has_original_file
        FROM medical_records
        WHERE patient_id = ?
        ORDER BY created_at DESC
    """, (patient_id,)).fetchall()

    return jsonify([dict(row) for row in rows])


@doctor_bp.get("/records/<int:record_id>/document")
def record_document(record_id):
    if not require_doctor():
        return jsonify({"error": "Approved doctor access required"}), 403

    row = get_db().execute("""
        SELECT r.filename, r.storage_name, r.mime_type
        FROM medical_records r
        JOIN doctor_patient_assignments a ON a.patient_id = r.patient_id
        WHERE r.id = ? AND a.doctor_id = ?
    """, (record_id, session["user_id"])).fetchone()

    if not row:
        return jsonify({"error": "Document not found or not assigned"}), 404
    if not row["storage_name"]:
        return jsonify({"error": "Original document is unavailable. The patient must upload it again."}), 404

    path = Path(current_app.instance_path) / "medical_documents" / Path(row["storage_name"]).name
    if not path.is_file():
        return jsonify({"error": "Stored document is missing"}), 404

    response = send_file(path, mimetype=row["mime_type"] or "application/octet-stream", as_attachment=False, download_name=row["filename"])
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "private, no-store"
    return response


@doctor_bp.get("/records/<int:record_id>")
def record_details(record_id):
    if not require_doctor():
        return jsonify({"error": "Approved doctor access required"}), 403

    row = get_db().execute("""
        SELECT r.id, r.patient_id, r.record_type,
               r.filename, r.extracted_text,
               r.structured_data, r.review_status, r.created_at
        FROM medical_records r
        JOIN doctor_patient_assignments a
          ON a.patient_id = r.patient_id
        WHERE r.id = ? AND a.doctor_id = ?
    """, (record_id, session["user_id"])).fetchone()

    if not row:
        return jsonify({"error": "Record not found or not assigned"}), 404

    result = dict(row)
    result["structured_data"] = parse_json(
        result["structured_data"], {}
    )

    return jsonify(result)


@doctor_bp.get("/patients/<int:patient_id>/assessments")
def patient_assessments(patient_id):
    if not require_doctor():
        return jsonify({"error": "Approved doctor access required"}), 403

    if not assigned_patient(patient_id):
        return jsonify({"error": "Patient not assigned to this doctor"}), 403

    rows = get_db().execute("""
        SELECT id, assessment_json,
               clinical_review_required, created_at
        FROM medication_assessments
        WHERE patient_id = ?
        ORDER BY created_at DESC
    """, (patient_id,)).fetchall()

    return jsonify([
        {
            "id": row["id"],
            "assessment": parse_json(row["assessment_json"], {}),
            "clinical_review_required": bool(
                row["clinical_review_required"]
            ),
            "created_at": row["created_at"]
        }
        for row in rows
    ])


@doctor_bp.get("/assessments/<int:assessment_id>")
def assessment_details(assessment_id):
    if not require_doctor():
        return jsonify({"error": "Approved doctor access required"}), 403

    row = get_db().execute("""
        SELECT m.id, m.patient_id, m.assessment_json,
               m.clinical_review_required, m.created_at
        FROM medication_assessments m
        JOIN doctor_patient_assignments a
          ON a.patient_id = m.patient_id
        WHERE m.id = ? AND a.doctor_id = ?
    """, (assessment_id, session["user_id"])).fetchone()

    if not row:
        return jsonify({"error": "Assessment not found"}), 404

    return jsonify({
        "id": row["id"],
        "patient_id": row["patient_id"],
        "assessment": parse_json(row["assessment_json"], {}),
        "clinical_review_required": bool(
            row["clinical_review_required"]
        ),
        "created_at": row["created_at"]
    })


@doctor_bp.post("/records/<int:record_id>/review")
def review_record(record_id):
    if not require_doctor():
        return jsonify({"error": "Approved doctor access required"}), 403

    data = request.get_json(silent=True) or {}
    decision = data.get("decision")
    notes = data.get("notes", "")

    if decision not in {"reviewed", "requires_follow_up"}:
        return jsonify({"error": "Invalid review decision"}), 400

    if not isinstance(notes, str) or len(notes) > 2000:
        return jsonify({"error": "Review notes must be text up to 2000 characters"}), 400

    db = get_db()

    record = db.execute("""
        SELECT r.patient_id
        FROM medical_records r
        JOIN doctor_patient_assignments a
          ON a.patient_id = r.patient_id
        WHERE r.id = ? AND a.doctor_id = ?
    """, (record_id, session["user_id"])).fetchone()

    if not record:
        return jsonify({"error": "Record not found or not assigned"}), 404

    try:
        db.execute("""
            UPDATE medical_records
            SET review_status = ?, review_notes = ?,
                reviewed_by = ?, reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (decision, notes.strip(), session["user_id"], record_id))

        db.execute("""
            INSERT INTO medical_record_reviews
                (record_id, doctor_id, decision, notes)
            VALUES (?, ?, ?, ?)
        """, (record_id, session["user_id"], decision, notes.strip()))

        db.execute("""
            INSERT INTO audit_logs (actor_id, action, target_id)
            VALUES (?, ?, ?)
        """, (
            session["user_id"],
            "medical_record_" + decision,
            record_id
        ))

        db.commit()

        return jsonify({
            "message": "Clinical review status updated",
            "record_id": record_id,
            "review_status": decision,
            "notes_saved": bool(notes.strip())
        })

    except Exception:
        db.rollback()
        return jsonify({"error": "Could not save clinical review"}), 500
