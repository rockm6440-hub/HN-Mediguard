class PatientAssistant:
    """Local, record-grounded assistant for explaining saved patient information."""

    @staticmethod
    def _medicine_entries(patient_record):
        entries = []
        assessment = patient_record.get("assessment", {})
        if isinstance(assessment, dict):
            nested = assessment.get("assessment", {})
            source = nested if isinstance(nested, dict) and nested else assessment
            for item in source.get("medications", []) or []:
                if isinstance(item, dict):
                    entries.append(item)
                elif isinstance(item, str):
                    entries.append({"medicine_name": item})
            for item in assessment.get("combined_medications", []) or []:
                if isinstance(item, str):
                    entries.append({"medicine_name": item})
        for record in patient_record.get("records", []) or []:
            if not isinstance(record, dict):
                continue
            document = record.get("document", {})
            if isinstance(document, dict):
                for item in document.get("medicines", []) or []:
                    if isinstance(item, dict):
                        entries.append(item)
        unique = {}
        for item in entries:
            name = item.get("medicine_name") or item.get("name")
            if isinstance(name, str) and name.strip():
                unique[name.strip().casefold()] = item
        return list(unique.values())

    def answer(self, question, patient_record):
        original_question = str(question).strip()
        question = original_question.casefold()
        assessment = patient_record.get("assessment", {})
        nested = assessment.get("assessment", {}) if isinstance(assessment, dict) else {}
        clinical = nested if isinstance(nested, dict) and nested else assessment
        findings = clinical.get("findings", []) if isinstance(clinical, dict) else []
        medicines = self._medicine_entries(patient_record)
        names = [item.get("medicine_name") or item.get("name") for item in medicines]

        if any(word in question for word in ("allergy", "allergic")):
            allergies = patient_record.get("allergies", [])
            if isinstance(allergies, str):
                allergies = [item.strip() for item in allergies.split(",") if item.strip()]
            answer = (
                "Your record lists these allergies: " + ", ".join(allergies) + "."
                if allergies else
                "I cannot see any allergy details saved in your profile. That does not mean you have no allergies. Please update your profile and confirm them with your care team."
            )
            return {"answer": answer, "source": "Patient profile", "clinical_review_required": True}

        if any(word in question for word in ("dose", "dosage", "how much", "when should", "frequency", "take")):
            details = []
            for item in medicines:
                name = item.get("medicine_name") or item.get("name")
                dosage = item.get("dosage")
                frequency = item.get("frequency")
                if dosage or frequency:
                    details.append(f"{name}: {dosage or 'dose not extracted'}; {frequency or 'frequency not extracted'}")
            if details:
                answer = "Your uploaded document appears to contain: " + "; ".join(details) + ". Please compare this with the original prescription because text extraction can make mistakes. Do not change a dose based on this summary."
            else:
                answer = "I cannot find a verified dose or schedule in the information currently saved. Please check the original prescription or ask your pharmacist or doctor. Do not guess or change a dose."
            return {"answer": answer, "source": "Extracted medical documents", "clinical_review_required": True}

        if any(word in question for word in ("medicine", "medication", "drug", "tablet", "prescription")):
            answer = (
                "The medicines currently visible in your saved records are: " + ", ".join(names) + "."
                if names else
                "I cannot find any medicine names in your saved records yet. You can upload a prescription or ask your care team to add the medication information."
            )
            return {"answer": answer, "source": "Patient records and medication assessment", "clinical_review_required": True}

        if any(word in question for word in ("risk", "interaction", "warning", "safe", "danger")):
            messages = [item.get("message", "Clinical review required.") for item in findings if isinstance(item, dict)]
            answer = (
                "Your latest assessment recorded these points: " + " ".join(messages)
                if messages else
                "No interaction finding is shown in the latest saved assessment. A missing database finding does not prove that a medicine combination is safe."
            )
            return {"answer": answer, "source": "Medication assessment", "clinical_review_required": True}

        if any(word in question for word in ("history", "condition", "medical record", "report")):
            history = patient_record.get("medical_history") or "No medical history is saved in your profile."
            return {"answer": "Here is the medical history currently saved in your profile: " + str(history), "source": "Patient profile", "clinical_review_required": True}

        return {
            "answer": (
                "I can help explain the medicines, extracted dose details, recorded allergies, "
                "medical history and medication findings saved in your MediGuard account. "
                "Try asking, for example, “Which medicines are in my record?”, “What allergies are recorded?” "
                "or “What did my latest interaction assessment find?”. I cannot diagnose, prescribe, "
                "confirm a dose, or recommend starting or stopping a medicine."
            ),
            "source": "HN-MediGuard patient assistant",
            "clinical_review_required": True
        }
