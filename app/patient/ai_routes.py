
import json

from flask import Blueprint, request, jsonify, session

from app.services.database import get_db
from app.services.ai_service import MediGuardAI

ai_bp = Blueprint("patient_ai", __name__)
medi_guard = MediGuardAI()


def require_patient():
    if session.get("role") != "patient":
        return False

    user = get_db().execute("""
        SELECT account_status
        FROM users
        WHERE id = ? AND role = 'patient'
    """, (session.get("user_id"),)).fetchone()

    return bool(user and user["account_status"] == "active")


@ai_bp.post("/analyze-document")
def analyze_document():

    if not require_patient():
        return jsonify({"error": "Active patient access required"}), 403

    uploaded = request.files.get("file")

    if not uploaded or not uploaded.filename:
        return jsonify({
            "error": "Upload a prescription or medical PDF/image"
        }), 400

    content = uploaded.read()

    if not content:
        return jsonify({"error": "Uploaded file is empty"}), 400

    db = get_db()

    try:
        profile = db.execute("""
            SELECT date_of_birth, allergies, medical_history
            FROM patient_profiles
            WHERE user_id = ?
        """, (session["user_id"],)).fetchone()

        if not profile:
            return jsonify({"error": "Patient profile not found"}), 404

        patient_data = dict(profile)

        result = medi_guard.analyze_document(
            content,
            uploaded.filename,
            patient=patient_data
        )

        cursor = db.execute("""
            INSERT INTO medical_records
            (
                patient_id,
                record_type,
                filename,
                extracted_text,
                structured_data,
                review_status
            )
            VALUES (?, ?, ?, ?, ?, 'pending')
        """, (
            session["user_id"],
            "prescription",
            uploaded.filename,
            result["document"].get("extracted_text", ""),
            json.dumps(result, default=str)
        ))

        db.execute("""
            INSERT INTO medication_assessments
            (
                patient_id,
                assessment_json,
                clinical_review_required
            )
            VALUES (?, ?, 1)
        """, (
            session["user_id"],
            json.dumps(result["assessment"], default=str)
        ))

        db.execute("""
            INSERT INTO audit_logs (actor_id, action, target_id)
            VALUES (?, ?, ?)
        """, (
            session["user_id"],
            "patient_document_analyzed",
            cursor.lastrowid
        ))

        db.commit()

        return jsonify({
            "record_id": cursor.lastrowid,
            "result": result,
            "clinical_review_required": True,
            "message": "Document analyzed and saved. Clinical review is required."
        }), 201

    except ValueError as error:
        db.rollback()
        return jsonify({"error": str(error)}), 400

    except Exception:
        db.rollback()
        return jsonify({
            "error": "Document analysis failed. Please check the file and try again."
        }), 500
