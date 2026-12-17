
import json

from flask import Blueprint, request, jsonify, session

from app.services.database import get_db
from app.ai.assessment.engine import MedicationAssessmentEngine
from app.ai.visualization.dashboard import MedicationDashboard
from app.ai.drug_information.label_evidence import OpenFDALabelEvidence
from app.ai.drug_information.dailymed_evidence import DailyMedEvidence
from app.ai.drug_information.medlineplus_evidence import MedlinePlusEvidence

doctor_ai_bp = Blueprint("doctor_ai", __name__)

assessment_engine = MedicationAssessmentEngine()
dashboard = MedicationDashboard()
_reference_services = None


def get_reference_services():
    global _reference_services
    if _reference_services is None:
        _reference_services = (
            OpenFDALabelEvidence(),
            DailyMedEvidence(),
            MedlinePlusEvidence()
        )
    return _reference_services


def build_medicine_references(medicines):
    try:
        openfda, dailymed, medlineplus = get_reference_services()
        references = {}
        for medicine in medicines:
            references[medicine] = {
                "openfda_labels": openfda.search(medicine, limit=2),
                "dailymed_labels": dailymed.search(medicine, limit=1),
                "patient_education": medlineplus.search(medicine, limit=2)
            }
        return references
    except (OSError, ValueError, TypeError):
        # Interaction assessment remains available when an optional
        # educational reference dataset cannot be loaded.
        return {}


def get_active_doctor():
    return get_db().execute("""
        SELECT u.id
        FROM users u
        JOIN doctor_profiles d ON d.user_id = u.id
        WHERE u.id = ?
          AND u.role = 'doctor'
          AND u.account_status = 'active'
          AND d.approval_status = 'approved'
    """, (session.get("user_id"),)).fetchone()


def get_previous_medications(db, patient_id):
    rows = db.execute("""
        SELECT structured_data
        FROM medical_records
        WHERE patient_id = ?
        ORDER BY created_at DESC
    """, (patient_id,)).fetchall()

    medicines = []

    for row in rows:
        try:
            record = json.loads(row["structured_data"] or "{}")
            document = record.get("document", {})
            extracted = document.get("medicines", [])

            for item in extracted:
                name = item.get("medicine_name")

                if isinstance(name, str) and name.strip():
                    medicines.append(name.strip())

        except (ValueError, TypeError, AttributeError):
            continue

    return list(dict.fromkeys(medicines))


@doctor_ai_bp.post("/patients/<int:patient_id>/assess")
def assess_prescription(patient_id):

    db = get_db()

    if not get_active_doctor():
        return jsonify({"error": "Approved doctor access required"}), 403

    assignment = db.execute("""
        SELECT 1
        FROM doctor_patient_assignments
        WHERE doctor_id = ? AND patient_id = ?
    """, (session["user_id"], patient_id)).fetchone()

    if not assignment:
        return jsonify({
            "error": "Patient is not assigned to this doctor"
        }), 403

    patient = db.execute("""
        SELECT date_of_birth, allergies, medical_history
        FROM patient_profiles
        WHERE user_id = ?
    """, (patient_id,)).fetchone()

    if not patient:
        return jsonify({"error": "Patient profile not found"}), 404

    data = request.get_json(silent=True) or {}
    new_medicines = data.get("medications")

    if not isinstance(new_medicines, list) or not new_medicines:
        return jsonify({
            "error": "Provide a non-empty medications list"
        }), 400

    if any(
        not isinstance(item, str) or not item.strip()
        for item in new_medicines
    ):
        return jsonify({
            "error": "Every medication must be a non-empty string"
        }), 400

    previous_medicines = get_previous_medications(db, patient_id)

    # Keep previous and newly submitted medicines distinguishable.
    all_medicines = list(dict.fromkeys(
        previous_medicines + [item.strip() for item in new_medicines]
    ))

    patient_data = dict(patient)

    try:
        assessment = assessment_engine.assess(
            all_medicines,
            patient_data
        )

        visualization = dashboard.generate(assessment)
        medicine_references = build_medicine_references(all_medicines)

        result = {
            "assessment": assessment,
            "visualization": visualization,
            "medicine_reference_evidence": medicine_references,
            "previous_medications": previous_medicines,
            "new_medications": new_medicines,
            "combined_medications": all_medicines,
            "clinical_review_required": True,
            "disclaimer": (
                "Decision support only. Verify the patient's medication "
                "history and clinical evidence before prescribing."
            )
        }

        db.execute("""
            INSERT INTO medication_assessments
            (patient_id, assessment_json, clinical_review_required)
            VALUES (?, ?, 1)
        """, (patient_id, json.dumps(result, default=str)))

        db.execute("""
            INSERT INTO audit_logs (actor_id, action, target_id)
            VALUES (?, ?, ?)
        """, (
            session["user_id"],
            "doctor_medication_assessment",
            patient_id
        ))

        db.commit()

        return jsonify(result), 201

    except Exception:
        db.rollback()
        return jsonify({
            "error": "Medication assessment failed"
        }), 500
