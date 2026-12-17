class ConversationContext:
    """Resolve short follow-up questions without inventing clinical facts."""

    FOLLOW_UP_TERMS = (
        "tell me more",
        "explain that",
        "what about that",
        "what about it",
        "more about it",
        "the other one",
        "that medicine",
        "this medicine"
    )

    @classmethod
    def resolve(cls, question, history):
        lowered = str(question or "").strip().casefold()
        if not history or not any(
            term in lowered for term in cls.FOLLOW_UP_TERMS
        ):
            return str(question or "").strip()

        last = history[-1]
        response_type = last.get("response_type")
        context = last.get("context") or {}
        medicine = context.get("current_medicine")

        if response_type == "medicine_education" and medicine:
            return f"Explain the saved medicine {medicine} in more detail"
        if response_type == "drug_interactions":
            return "Explain the saved drug interaction findings"
        if response_type == "dosage_information":
            return "Explain the saved prescription dose details"
        if response_type == "allergies":
            return "Explain the recorded allergies"
        if response_type == "documented_conditions":
            return "Explain the documented conditions"
        if response_type == "medication_list":
            return "Explain the saved medication list"
        if response_type == "clinical_summary":
            return "Explain the saved clinical summary"
        if response_type == "missing_information":
            return "Explain the missing patient information"

        return str(question or "").strip()
