
import json

from flask import Blueprint, request, jsonify, session

from app.services.database import get_db
from app.ai.nlp.patient_assistant import PatientAssistant

patient_bp = Blueprint("patient", __name__)
assistant = PatientAssistant()


def require_patient():
    if session.get("role") != "patient":
        return False

    user = get_db().execute("""
        SELECT id
        FROM users
        WHERE id = ?
          AND role = 'patient'
          AND account_status = 'active'
    """, (session.get("user_id"),)).fetchone()

    return user is not None


def parse_json(value, fallback):
    try:
        return json.loads(value) if value else fallback
    except (ValueError, TypeError):
        return fallback


@patient_bp.get("/profile")
def profile():
    if not require_patient():
        return jsonify({"error": "Active patient access required"}), 403

    row = get_db().execute("""
        SELECT u.id, u.full_name, u.email,
               p.date_of_birth, p.allergies, p.medical_history
        FROM users u
        JOIN patient_profiles p ON p.user_id = u.id
        WHERE u.id = ?
    """, (session["user_id"],)).fetchone()

    if not row:
        return jsonify({"error": "Patient profile not found"}), 404

    return jsonify(dict(row))


@patient_bp.put("/profile")
def update_profile():
    if not require_patient():
        return jsonify({"error": "Active patient access required"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A JSON object is required"}), 400

    db = get_db()

    current = db.execute("""
        SELECT date_of_birth, allergies, medical_history
        FROM patient_profiles
        WHERE user_id = ?
    """, (session["user_id"],)).fetchone()

    if not current:
        return jsonify({"error": "Patient profile not found"}), 404

    values = {}

    for field in ("date_of_birth", "allergies", "medical_history"):
        value = data.get(field, current[field])

        if value is not None and not isinstance(value, str):
            return jsonify({
                "error": f"{field} must be text or null"
            }), 400

        values[field] = value

    try:
        db.execute("""
            UPDATE patient_profiles
            SET date_of_birth = ?,
                allergies = ?,
                medical_history = ?
            WHERE user_id = ?
        """, (
            values["date_of_birth"],
            values["allergies"] or "",
            values["medical_history"] or "",
            session["user_id"]
        ))

        db.execute("""
            INSERT INTO audit_logs (actor_id, action, target_id)
            VALUES (?, 'patient_profile_updated', ?)
        """, (session["user_id"], session["user_id"]))

        db.commit()

        return jsonify({"message": "Patient profile updated"})

    except Exception:
        db.rollback()
        return jsonify({"error": "Profile update failed"}), 500


@patient_bp.get("/records")
def records():
    if not require_patient():
        return jsonify({"error": "Active patient access required"}), 403

    rows = get_db().execute("""
        SELECT id, record_type, filename,
               review_status, created_at,
               (storage_name IS NOT NULL) AS has_original_file
        FROM medical_records
        WHERE patient_id = ?
        ORDER BY created_at DESC
    """, (session["user_id"],)).fetchall()

    return jsonify([dict(row) for row in rows])


@patient_bp.get("/records/<int:record_id>")
def record_details(record_id):
    if not require_patient():
        return jsonify({"error": "Active patient access required"}), 403

    row = get_db().execute("""
        SELECT id, record_type, filename, extracted_text,
               structured_data, review_status, created_at
        FROM medical_records
        WHERE id = ? AND patient_id = ?
    """, (record_id, session["user_id"])).fetchone()

    if not row:
        return jsonify({"error": "Medical record not found"}), 404

    result = dict(row)
    result["structured_data"] = parse_json(
        result["structured_data"], {}
    )

    return jsonify(result)


@patient_bp.get("/assessments")
def assessments():
    if not require_patient():
        return jsonify({"error": "Active patient access required"}), 403

    rows = get_db().execute("""
        SELECT id, assessment_json,
               clinical_review_required, created_at
        FROM medication_assessments
        WHERE patient_id = ?
        ORDER BY created_at DESC
    """, (session["user_id"],)).fetchall()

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


@patient_bp.get("/assessments/<int:assessment_id>")
def assessment_details(assessment_id):
    if not require_patient():
        return jsonify({"error": "Active patient access required"}), 403

    row = get_db().execute("""
        SELECT id, assessment_json,
               clinical_review_required, created_at
        FROM medication_assessments
        WHERE id = ? AND patient_id = ?
    """, (assessment_id, session["user_id"])).fetchone()

    if not row:
        return jsonify({"error": "Assessment not found"}), 404

    return jsonify({
        "id": row["id"],
        "assessment": parse_json(row["assessment_json"], {}),
        "clinical_review_required": bool(
            row["clinical_review_required"]
        ),
        "created_at": row["created_at"]
    })


@patient_bp.post("/assistant")
def ask_assistant():
    if not require_patient():
        return jsonify({"error": "Active patient access required"}), 403

    data = request.get_json(silent=True) or {}
    question = data.get("question", "")

    if not isinstance(question, str) or not question.strip():
        return jsonify({"error": "A question is required"}), 400

    if len(question) > 2000:
        return jsonify({"error": "Question is too long"}), 400

    db = get_db()

    latest = db.execute("""
        SELECT assessment_json
        FROM medication_assessments
        WHERE patient_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 1
    """, (session["user_id"],)).fetchone()

    profile = db.execute("""
        SELECT allergies, medical_history
        FROM patient_profiles
        WHERE user_id = ?
    """, (session["user_id"],)).fetchone()

    recent_records = db.execute("""
        SELECT structured_data
        FROM medical_records
        WHERE patient_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 10
    """, (session["user_id"],)).fetchall()

    patient_record = {
        "assessment": parse_json(
            latest["assessment_json"], {}
        ) if latest else {},
        "records": [
            parse_json(row["structured_data"], {})
            for row in recent_records
        ],
        "allergies": [
            item.strip()
            for item in (profile["allergies"] or "").split(",")
            if item.strip()
        ] if profile else [],
        "medical_history": profile["medical_history"] or ""
        if profile else ""
    }

    try:
        answer = assistant.answer(question.strip(), patient_record)
        return jsonify(answer)
    except Exception:
        return jsonify({
            "error": "Patient assistant is temporarily unavailable"
        }), 500
