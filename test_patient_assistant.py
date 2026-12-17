from app.ai.nlp.patient_assistant import PatientAssistant


def test_assistant_lists_medicines_from_saved_documents():
    result = PatientAssistant().answer(
        "Which medicines are recorded?",
        {"records": [{"document": {"medicines": [
            {"medicine_name": "Metformin", "dosage": "500 mg"}
        ]}}]}
    )
    assert "Metformin" in result["answer"]
    assert result["response_type"] == "medication_list"
    assert result["clinical_review_required"] is True


def test_assistant_explains_saved_interaction_without_claiming_safety():
    record = {"assessment": {"interaction_assessment": {
        "interactions": [{
            "medicine_a": "Drug A", "medicine_b": "Drug B",
            "status": "interaction_recorded", "severity": "Major"
        }]
    }}}
    result = PatientAssistant().answer("Do these medicines interact?", record)
    assert "Drug A + Drug B" in result["answer"]
    assert "Major" in result["answer"]
    assert result["response_type"] == "drug_interactions"


def test_assistant_does_not_invent_dosage():
    result = PatientAssistant().answer(
        "What is my dosage?",
        {"records": [{"document": {"medicines": [
            {"medicine_name": "Metformin"}
        ]}}]}
    )
    assert "cannot find a dose" in result["answer"]
    assert "Do not guess" in result["answer"]


def test_assistant_reports_only_documented_conditions():
    result = PatientAssistant().answer(
        "What disease do I have?",
        {"medical_history": "Type 2 diabetes"}
    )
    assert "Type 2 diabetes" in result["answer"]
    assert "not a diagnosis" in result["answer"]


def test_assistant_does_not_diagnose_when_no_condition_is_recorded():
    result = PatientAssistant().answer("Identify my disease", {})
    assert "cannot identify or diagnose" in result["answer"]


def test_assistant_refuses_personalized_medicine_recommendation():
    result = PatientAssistant().answer("Which medicine should I take?", {})
    assert result["response_type"] == "prescribing_request"
    assert "cannot select or recommend a medicine" in result["answer"]


def test_assistant_escalates_emergency_symptoms():
    result = PatientAssistant().answer("I have severe chest pain", {})
    assert result["response_type"] == "urgent_escalation"
    assert "emergency" in result["answer"].lower()
