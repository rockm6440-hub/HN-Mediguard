import json


def parse_json(value, fallback):
    try:
        return json.loads(value) if value else fallback
    except (ValueError, TypeError):
        return fallback


def build_patient_record(db, patient_id, record_limit=10):
    latest = db.execute("""
        SELECT assessment_json
        FROM medication_assessments
        WHERE patient_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 1
    """, (patient_id,)).fetchone()

    profile = db.execute("""
        SELECT date_of_birth, allergies, medical_history
        FROM patient_profiles
        WHERE user_id = ?
    """, (patient_id,)).fetchone()

    recent_records = db.execute("""
        SELECT id, record_type, review_status, created_at, structured_data
        FROM medical_records
        WHERE patient_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT ?
    """, (patient_id, record_limit)).fetchall()

    records = []
    for row in recent_records:
        record = parse_json(row["structured_data"], {})
        if isinstance(record, dict):
            record.setdefault("record_id", row["id"])
            record.setdefault("record_type", row["record_type"])
            record.setdefault("review_status", row["review_status"])
            record.setdefault("created_at", row["created_at"])
        records.append(record)

    return {
        "assessment": parse_json(
            latest["assessment_json"], {}
        ) if latest else {},
        "records": records,
        "allergies": [
            item.strip()
            for item in (profile["allergies"] or "").split(",")
            if item.strip()
        ] if profile else [],
        "medical_history": profile["medical_history"] or ""
        if profile else "",
        "date_of_birth": profile["date_of_birth"] or ""
        if profile else ""
    }
