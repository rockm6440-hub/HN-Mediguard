class PatientAssistant:

    def answer(self, question, patient_record):
        question = question.casefold().strip()

        assessment = patient_record.get("assessment", {})
        medications = assessment.get("medications", [])
        findings = assessment.get("findings", [])

        if any(word in question for word in ("medicine", "medication", "drug")):
            return {
                "answer": "Your recorded medicines are: "
                + (", ".join(map(str, medications)) or "No medicines recorded."),
                "source": "Patient medication record",
                "clinical_review_required": True
            }

        if any(word in question for word in ("risk", "interaction", "warning")):
            messages = [
                item.get("message", "Clinical review required.")
                for item in findings
            ]
            return {
                "answer": "Recorded medication findings: "
                + (" ".join(messages) if messages else
                   "No findings were generated. This does not prove the medicines are safe."),
                "source": "Medication assessment",
                "clinical_review_required": True
            }

        if any(word in question for word in ("allergy", "allergic")):
            allergies = patient_record.get("allergies", [])
            return {
                "answer": "Your recorded allergies are: "
                + (", ".join(map(str, allergies)) if allergies else
                   "No allergy information is recorded. Please ask your healthcare professional to verify it."),
                "source": "Patient profile",
                "clinical_review_required": True
            }

        return {
            "answer": (
                "I can explain your recorded medicines, allergies and "
                "medication assessment findings. I cannot diagnose, "
                "prescribe or recommend changing a dose. Please ask "
                "your doctor about questions not covered by your records."
            ),
            "source": "HN-MediGuard patient assistant",
            "clinical_review_required": True
        }
