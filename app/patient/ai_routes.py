
import json
import os
import uuid
from pathlib import Path

from flask import Blueprint, request, jsonify, session, current_app
from werkzeug.utils import secure_filename

from app.services.database import get_db
from app.services.audit import audit_event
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

    safe_name = secure_filename(uploaded.filename)
    extension = Path(safe_name).suffix.lower()
    allowed = {
        ".pdf": "application/pdf",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    }
    if extension not in allowed:
        return jsonify({
            "error": "Only PDF, DOCX, PNG, JPG and WEBP files are supported"
        }), 400

    content = uploaded.read(15 * 1024 * 1024 + 1)
    if len(content) > 15 * 1024 * 1024:
        return jsonify({"error": "File must be 15 MB or smaller"}), 413

    if not content:
        return jsonify({"error": "Uploaded file is empty"}), 400

    valid_signature = (
        (extension == ".pdf" and content.startswith(b"%PDF-")) or
        (extension == ".png" and content.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10]))) or
        (extension in {".jpg", ".jpeg"} and content.startswith(bytes([255, 216, 255]))) or
        (extension == ".webp" and content.startswith(b"RIFF") and content[8:12] == b"WEBP") or
        (extension == ".docx" and content.startswith(b"PK\x03\x04"))
    )
    if not valid_signature:
        return jsonify({"error": "The file content does not match its extension"}), 400

    db = get_db()
    stored_path = None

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

        storage_dir = (Path("/tmp/mediguard-medical-documents") if os.getenv("VERCEL") else Path(current_app.instance_path) / "medical_documents")
        storage_dir.mkdir(parents=True, exist_ok=True)
        storage_name = uuid.uuid4().hex + extension
        stored_path = storage_dir / storage_name
        stored_path.write_bytes(content)
        mime_type = allowed[extension]

        cursor = db.execute("""
            INSERT INTO medical_records
            (
                patient_id,
                record_type,
                filename,
                extracted_text,
                structured_data,
                review_status,
                storage_name,
                mime_type,
                file_size
            )
            VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)
        """, (
            session["user_id"],
            result["document"].get("record_type", "medical_report"),
            safe_name,
            result["document"].get("extracted_text", ""),
            json.dumps(result, default=str),
            storage_name,
            mime_type,
            len(content)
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

        audit_event(
            "patient_document_analyzed",
            target_id=cursor.lastrowid,
            target_type="medical_record"
        )

        db.commit()

        return jsonify({
            "record_id": cursor.lastrowid,
            "result": result,
            "clinical_review_required": True,
            "message": "Document analyzed and saved. Clinical review is required."
        }), 201

    except ValueError as error:
        db.rollback()
        if stored_path and stored_path.exists(): stored_path.unlink()
        return jsonify({"error": str(error)}), 400

    except Exception:
        db.rollback()
        if stored_path and stored_path.exists(): stored_path.unlink()
        return jsonify({
            "error": "Document analysis failed. Please check the file and try again."
        }), 500
