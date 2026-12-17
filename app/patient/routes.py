
import json

from flask import Blueprint, request, jsonify, session

from app.services.database import get_db
from app.services.audit import audit_event
from app.services.conversation import load_conversation, save_conversation
from app.services.patient_record import build_patient_record
from app.services.audit import audit_event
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

    if values["date_of_birth"] and len(values["date_of_birth"]) > 10:
        return jsonify({"error": "date_of_birth is too long"}), 400
    if values["allergies"] and len(values["allergies"]) > 2000:
        return jsonify({"error": "allergies is too long"}), 400
    if values["medical_history"] and len(values["medical_history"]) > 5000:
        return jsonify({"error": "medical_history is too long"}), 400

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

        audit_event(
            "patient_profile_updated",
            target_id=session["user_id"],
            target_type="patient_profile"
        )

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


@patient_bp.post("/records/<int:record_id>/verify-extraction")
def verify_extraction(record_id):
    if not require_patient():
        return jsonify({"error": "Active patient access required"}), 403

    data = request.get_json(silent=True) or {}
    confirmed = data.get("confirmed")
    notes = data.get("notes", "")

    if confirmed is not True:
        return jsonify({
            "error": "confirmed must be true after reviewing the extracted text"
        }), 400
    if not isinstance(notes, str) or len(notes) > 1000:
        return jsonify({
            "error": "Review notes must be text up to 1000 characters"
        }), 400

    db = get_db()
    record = db.execute("""
        SELECT id
        FROM medical_records
        WHERE id = ? AND patient_id = ?
    """, (record_id, session["user_id"])).fetchone()

    if not record:
        return jsonify({"error": "Medical record not found"}), 404

    db.execute("""
        UPDATE medical_records
        SET review_status = 'patient_verified',
            review_notes = ?,
            reviewed_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (notes.strip(), record_id))
    audit_event(
        "patient_extraction_verified",
        target_id=record_id,
        target_type="medical_record"
    )
    db.commit()

    return jsonify({
        "message": "Extracted information marked as reviewed",
        "record_id": record_id,
        "review_status": "patient_verified"
    })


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


@patient_bp.get("/laboratory-trends")
def laboratory_trends():
    if not require_patient():
        return jsonify({"error": "Active patient access required"}), 403

    rows = get_db().execute("""
        SELECT id, structured_data, created_at
        FROM medical_records
        WHERE patient_id = ?
        ORDER BY created_at ASC, id ASC
    """, (session["user_id"],)).fetchall()

    trends = []
    for row in rows:
        record = parse_json(row["structured_data"], {})
        if not isinstance(record, dict):
            continue

        clinical = record.get("clinical_information", {})
        if not isinstance(clinical, dict):
            clinical = {}
        structured = record.get("structured_record", {})
        if not isinstance(structured, dict):
            structured = {}

        values = clinical.get("laboratory_values", [])
        if not values:
            values = structured.get("laboratory_values", [])

        for item in values or []:
            if not isinstance(item, dict):
                continue
            label = item.get("label")
            value = item.get("value")
            unit = item.get("unit")
            if not label or value is None:
                continue
            try:
                numeric_value = float(value)
            except (TypeError, ValueError):
                continue
            trends.append({
                "record_id": row["id"],
                "created_at": row["created_at"],
                "label": str(label),
                "value": numeric_value,
                "unit": unit,
                "source_page": item.get("source_page"),
                "source_text": item.get("source_text")
            })

    return jsonify(trends)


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
    patient_record = build_patient_record(db, session["user_id"])
    history = load_conversation(
        db,
        session["user_id"],
        session["user_id"],
        "patient"
    )

    try:
        answer = assistant.answer(
            question.strip(),
            patient_record,
            conversation_history=history
        )
        history.extend([
            {
                "role": "user",
                "content": question.strip()
            },
            {
                "role": "assistant",
                "answer": answer.get("answer"),
                "response_type": answer.get("response_type"),
                "context": answer.get("context", {})
            }
        ])
        save_conversation(
            db,
            session["user_id"],
            session["user_id"],
            "patient",
            history
        )
        audit_event(
            "patient_assistant_question",
            target_id=session["user_id"],
            target_type="patient"
        )
        db.commit()
        return jsonify(answer)
    except Exception:
        return jsonify({
            "error": "Patient assistant is temporarily unavailable"
        }), 500
