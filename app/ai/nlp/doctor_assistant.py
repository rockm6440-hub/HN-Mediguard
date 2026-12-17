from app.ai.nlp.conversation_context import ConversationContext


class DoctorAssistant:
    """Deterministic, patient-record-grounded doctor conversation layer."""

    DISCLAIMER = (
        "Clinical decision support only. The doctor remains responsible for "
        "diagnosis, prescribing and treatment decisions."
    )

    def __init__(self):
        self._evidence_services = None

    @staticmethod
    def _reply(answer, source, response_type, context=None):
        return {
            "answer": answer,
            "source": source,
            "response_type": response_type,
            "context": context or {},
            "clinical_review_required": True,
            "disclaimer": DoctorAssistant.DISCLAIMER
        }

    @staticmethod
    def _as_list(value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        if isinstance(value, (list, tuple, set)):
            return [item for item in value if item]
        return []

    @staticmethod
    def _assessment(patient_record):
        assessment = patient_record.get("assessment", {})
        if isinstance(assessment, dict):
            nested = assessment.get("assessment")
            if isinstance(nested, dict):
                return nested
        return assessment if isinstance(assessment, dict) else {}

    def _answer_with_rules(self, question, patient_record):
        lowered = str(question or "").strip().casefold()
        assessment = self._assessment(patient_record)
        interactions = (
            assessment.get("interaction_assessment", {})
            .get("interactions", [])
        )
        findings = assessment.get("findings", []) or []
        medicines = assessment.get("medications", []) or []
        for record in patient_record.get("records", []) or []:
            if not isinstance(record, dict):
                continue
            document = record.get("document", {})
            if not isinstance(document, dict):
                continue
            for item in document.get("medicines", []) or []:
                name = (
                    item.get("medicine_name")
                    if isinstance(item, dict)
                    else item
                )
                if isinstance(name, str) and name not in medicines:
                    medicines.append(name)
        allergies = self._as_list(patient_record.get("allergies", []))
        history = patient_record.get("medical_history") or ""
        root_assessment = patient_record.get("assessment", {})
        reconciliation = (
            root_assessment.get("medication_reconciliation", {})
            if isinstance(root_assessment, dict) else {}
        )

        if any(term in lowered for term in (
            "summary", "summarize", "review", "overview", "reconcile"
        )):
            parts = [
                "Recorded medication list: "
                + (", ".join(str(item) for item in medicines) or "none saved")
            ]
            if allergies:
                parts.append("Recorded allergies: " + ", ".join(allergies))
            if history:
                parts.append("Recorded medical history: " + str(history))
            if interactions:
                parts.append(
                    f"Medication-pair evidence records: {len(interactions)}"
                )
            if findings:
                parts.append(f"Assessment findings: {len(findings)}")
            missing = assessment.get("missing_information", [])
            if missing:
                parts.append("Missing information: " + ", ".join(missing))
            if reconciliation:
                parts.append(
                    "Historical medicines: "
                    + (
                        ", ".join(reconciliation.get("historical_medicines", []))
                        or "none"
                    )
                )
                parts.append(
                    "Discontinued medicines: "
                    + (
                        ", ".join(reconciliation.get("discontinued_medicines", []))
                        or "none"
                    )
                )
            parts.append(
                "This is a structured review aid, not a diagnosis or prescription."
            )
            return self._reply(
                " ".join(parts),
                "Patient profile and latest medication assessment",
                "clinical_summary"
            )

        if any(term in lowered for term in (
            "interaction", "interact", "combination", "together"
        )):
            recorded = [
                item for item in interactions
                if item.get("status") == "interaction_recorded"
            ]
            lines = []
            for item in recorded:
                lines.append(
                    f"{item.get('medicine_a')} + {item.get('medicine_b')}: "
                    f"{item.get('severity', 'Unknown')} severity; "
                    f"{item.get('evidence_count', 0)} DDInter evidence record(s)."
                )
            if lines:
                answer = "Available DDInter evidence: " + " ".join(lines)
            else:
                answer = (
                    "No recorded interaction was found in the latest saved "
                    "assessment. This does not establish that a combination is safe."
                )
            return self._reply(
                answer,
                "Latest saved medication assessment and DDInter",
                "drug_interactions"
            )

        if "allerg" in lowered:
            answer = (
                "Recorded allergies: " + ", ".join(allergies)
                if allergies else
                "No allergy information is saved in the patient profile."
            )
            return self._reply(answer, "Patient profile", "allergies")

        if any(term in lowered for term in ("missing", "incomplete")):
            missing = assessment.get("missing_information", [])
            answer = (
                "Missing patient information: " + ", ".join(missing)
                if missing else
                "No missing-information flag is present in the latest assessment."
            )
            return self._reply(answer, "Latest medication assessment", "missing_information")

        if any(term in lowered for term in (
            "medicine", "medication", "drug", "reconcile"
        )):
            answer = (
                "Recorded medication list: "
                + (", ".join(str(item) for item in medicines) or "none saved")
                + ". Verify current, discontinued and historical status before "
                "using this list for a clinical decision."
            )
            return self._reply(
                answer,
                "Patient records and latest medication assessment",
                "medication_list"
            )

        return self._reply(
            "I can summarize the patient's saved medication list, allergies, "
            "documented history, missing information and DDInter interaction "
            "findings. I cannot diagnose, prescribe or discontinue medicine.",
            "HN-MediGuard doctor assistant",
            "general"
        )

    def answer(self, question, patient_record, conversation_history=None):
        resolved = ConversationContext.resolve(
            question,
            conversation_history or []
        )
        response = self._answer_with_rules(resolved, patient_record)

        try:
            from app.ai.nlp.llm_gateway import MedicalLanguageModel
            explanation = MedicalLanguageModel().explain(
                resolved,
                response,
                audience="doctor"
            )
        except Exception:
            explanation = None

        if explanation:
            response["answer"] = explanation
            response["ai_mode"] = "local_medical_language_model"
            response["ai_model"] = "configured local model"
        else:
            response["ai_mode"] = "evidence_grounded_fallback"
            response["ai_model"] = None

        response["explainability"] = {
            "factual_basis": response.get("source"),
            "generation_role": (
                "The local language model rewrites verified doctor-facing "
                "application findings."
                if explanation else
                "The deterministic doctor-facing response was used because "
                "the local language model was unavailable."
            ),
            "clinical_review_required": True
        }
        return response
