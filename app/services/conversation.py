import json


def load_conversation(db, actor_id, patient_id, assistant_role, limit=12):
    row = db.execute("""
        SELECT messages_json
        FROM assistant_conversations
        WHERE actor_id = ?
          AND patient_id = ?
          AND assistant_role = ?
    """, (actor_id, patient_id, assistant_role)).fetchone()

    if not row:
        return []

    try:
        messages = json.loads(row["messages_json"] or "[]")
    except (ValueError, TypeError):
        return []

    if not isinstance(messages, list):
        return []

    return messages[-limit:]


def save_conversation(
    db,
    actor_id,
    patient_id,
    assistant_role,
    messages,
    limit=12
):
    payload = json.dumps(messages[-limit:], default=str)
    db.execute("""
        INSERT INTO assistant_conversations (
            actor_id,
            patient_id,
            assistant_role,
            messages_json,
            updated_at
        )
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(actor_id, patient_id, assistant_role)
        DO UPDATE SET
            messages_json = excluded.messages_json,
            updated_at = CURRENT_TIMESTAMP
    """, (
        actor_id,
        patient_id,
        assistant_role,
        payload
    ))
