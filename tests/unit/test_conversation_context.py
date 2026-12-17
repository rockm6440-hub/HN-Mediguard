from app.ai.nlp.conversation_context import ConversationContext
from app.ai.nlp.doctor_assistant import DoctorAssistant


def test_follow_up_resolves_previous_medicine_context():
    history = [{
        "role": "assistant",
        "response_type": "medicine_education",
        "context": {"current_medicine": "Metformin"}
    }]
    resolved = ConversationContext.resolve("Tell me more", history)
    assert "Metformin" in resolved


def test_follow_up_resolves_medication_list_context():
    history = [{
        "role": "assistant",
        "response_type": "medication_list",
        "context": {}
    }]
    resolved = ConversationContext.resolve("Tell me more", history)
    assert "medication list" in resolved


def test_doctor_assistant_summarizes_only_saved_evidence():
    result = DoctorAssistant().answer(
        "Summarize this patient",
        {
            "allergies": ["Penicillin"],
            "medical_history": "Hypertension",
            "assessment": {
                "assessment": {
                    "medications": ["Metformin"],
                    "interaction_assessment": {"interactions": []},
                    "findings": [],
                    "missing_information": []
                }
            }
        }
    )
    assert "Metformin" in result["answer"]
    assert "Penicillin" in result["answer"]
    assert result["response_type"] == "clinical_summary"
    assert result["ai_mode"] == "evidence_grounded_fallback"
