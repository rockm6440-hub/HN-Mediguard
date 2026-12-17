"""Patient-facing conversational explanations grounded only in saved records.

This is deterministic clinical decision support, not a diagnostic or prescribing system.
"""

from app.ai.nlp.conversation_context import ConversationContext

class PatientAssistant:
    """Explain saved patient information with explicit uncertainty and safety limits."""

    DISCLAIMER = (
        "This is an information and medication-safety support tool, not a diagnosis "
        "or prescription. Do not start, stop, or change a medicine based on this reply. "
        "Confirm decisions with a qualified clinician or pharmacist."
    )

    def __init__(self):
        # Load reference datasets only when a patient asks an educational question.
        self._evidence_services = None

    def _get_evidence_services(self):
        if self._evidence_services is None:
            from app.ai.drug_information.label_evidence import OpenFDALabelEvidence
            from app.ai.drug_information.dailymed_evidence import DailyMedEvidence
            from app.ai.drug_information.medlineplus_evidence import MedlinePlusEvidence

            self._evidence_services = (
                OpenFDALabelEvidence(),
                DailyMedEvidence(),
                MedlinePlusEvidence()
            )
        return self._evidence_services

    @staticmethod
    def _evidence_text(value, limit=900):
        if isinstance(value, (list, tuple)):
            value = " ".join(str(item) for item in value if item)
        if isinstance(value, dict):
            value = " ".join(str(item) for item in value.values() if item)
        return " ".join(str(value or "").split())[:limit]

    def _dosage_label_references(self, medicines):
        references = []
        try:
            openfda, dailymed, _ = self._get_evidence_services()
            for item in medicines:
                name = item.get("medicine_name") or item.get("name")
                if not name:
                    continue
                for label in openfda.search(name, limit=1):
                    section = (label.get("sections") or {}).get(
                        "dosage_and_administration"
                    )
                    text = self._evidence_text(section, 900)
                    if text:
                        references.append(
                            f"{name} — openFDA general label reference: {text}"
                        )
                for label in dailymed.search(name, limit=1):
                    for section in label.get("sections") or []:
                        if not isinstance(section, dict):
                            continue
                        title = str(section.get("title") or "").casefold()
                        code = str(section.get("code") or "")
                        if "dosage" in title or code == "34068-7":
                            text = self._evidence_text(section.get("text"), 900)
                            if text:
                                references.append(
                                    f"{name} — DailyMed general label reference: {text}"
                                )
                            break
        except (OSError, ValueError, TypeError):
            return []
        return references[:3]

    def _medicine_education(self, question, medicines):
        names = [
            item.get("medicine_name") or item.get("name")
            for item in medicines
        ]
        lowered = question.casefold()
        matched = next(
            (name for name in names if name and name.casefold() in lowered),
            None
        )
        if not matched and len(names) == 1:
            matched = names[0]
        if not matched:
            return self._reply(
                "Please specify which medicine in your saved list you want to understand: "
                + ", ".join(name for name in names if name)
                + ". I will use the available reference information and distinguish it "
                "from your personal prescription.",
                "Patient medication list", "medicine_clarification"
            )

        try:
            openfda, dailymed, medlineplus = self._get_evidence_services()
            labels = openfda.search(matched, limit=2)
            daily_labels = dailymed.search(matched, limit=1)
            education = medlineplus.search(matched, limit=2)
        except (OSError, ValueError, TypeError):
            labels, daily_labels, education = [], [], []

        parts = [f"Reference information for {matched}:"]
        sources = []

        for item in education:
            summary = self._evidence_text(item.get("summary"), 1200)
            if summary:
                parts.append("Patient education (MedlinePlus): " + summary)
                sources.append(item.get("url") or "MedlinePlus")

        for item in labels:
            sections = item.get("sections") or {}
            for key, heading in (
                ("indications_and_usage", "FDA label — indications"),
                ("warnings", "FDA label — warnings"),
                ("do_not_use", "FDA label — do not use")
            ):
                text = self._evidence_text(sections.get(key), 700)
                if text:
                    parts.append(heading + ": " + text)
            if item.get("effective_time"):
                sources.append(
                    "openFDA label " + str(item["label_id"])
                    + " (effective " + str(item["effective_time"]) + ")"
                )

        for item in daily_labels:
            title = self._evidence_text(item.get("label_title"), 180)
            if title:
                sources.append("DailyMed: " + title)
            sections = item.get("sections") or []
            relevant = [
                self._evidence_text(section.get("text"), 600)
                for section in sections
                if isinstance(section, dict)
                and any(term in str(section.get("code", "")).lower()
                        for term in ("34067", "34068"))
            ]
            if relevant:
                parts.append("DailyMed label reference: " + " ".join(relevant[:1]))

        if len(parts) == 1:
            parts.append(
                "I could not find a sufficiently matched reference entry in the "
                "available local datasets. This does not mean the medicine has no "
                "warnings or known uses. Ask your pharmacist or clinician for the "
                "current official product information."
            )
        else:
            parts.append(
                "These are general reference sources, not a personalized diagnosis "
                "or instruction to start, stop, or change treatment. Check the exact "
                "product, strength and formulation with your pharmacist or clinician."
            )

        if sources:
            parts.append("Sources: " + "; ".join(dict.fromkeys(sources)) + ".")

        return self._reply(
            " ".join(parts),
            "MedlinePlus, openFDA and DailyMed local reference datasets",
            "medicine_education",
            {"current_medicine": matched}
        )

    @staticmethod
    def _as_list(value):
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        if isinstance(value, (list, tuple, set)):
            return [item for item in value if item]
        return []

    @classmethod
    def _medicine_entries(cls, patient_record):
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
            for item in record.get("medicines", []) or []:
                if isinstance(item, dict):
                    entries.append(item)

        unique = {}
        for item in entries:
            name = item.get("medicine_name") or item.get("name")
            if isinstance(name, str) and name.strip():
                unique.setdefault(name.strip().casefold(), item)
        return list(unique.values())

    @staticmethod
    def _interaction_data(assessment):
        if not isinstance(assessment, dict):
            return {}
        candidates = [assessment]
        if isinstance(assessment.get("assessment"), dict):
            candidates.append(assessment["assessment"])
        for candidate in candidates:
            result = candidate.get("interaction_assessment")
            if isinstance(result, dict):
                return result
        return {}

    @classmethod
    def _documented_conditions(cls, patient_record):
        conditions = []
        history = patient_record.get("medical_history")
        if isinstance(history, str) and history.strip():
            conditions.append(history.strip())
        for record in patient_record.get("records", []) or []:
            if not isinstance(record, dict):
                continue
            clinical = record.get("clinical_information", {})
            if isinstance(clinical, dict):
                conditions.extend(cls._as_list(clinical.get("condition")))
            nested = record.get("assessment", {})
            if isinstance(nested, dict):
                clinical = nested.get("clinical_information", {})
                if isinstance(clinical, dict):
                    conditions.extend(cls._as_list(clinical.get("condition")))
        return list(dict.fromkeys(item for item in conditions if isinstance(item, str)))

    @staticmethod
    def _reply(answer, source, response_type, context=None):
        return {
            "answer": answer,
            "source": source,
            "response_type": response_type,
            "context": context or {},
            "clinical_review_required": True,
            "disclaimer": PatientAssistant.DISCLAIMER
        }

    def _answer_with_rules(self, question, patient_record):
        question = str(question or "").strip()
        lowered = question.casefold()
        assessment = patient_record.get("assessment", {})
        medicines = self._medicine_entries(patient_record)
        names = [item.get("medicine_name") or item.get("name") for item in medicines]

        emergency_terms = (
            "cannot breathe", "can't breathe", "difficulty breathing",
            "severe chest pain", "unconscious", "stroke", "severe bleeding",
            "face drooping", "suicidal"
        )
        if any(term in lowered for term in emergency_terms):
            return self._reply(
                "Your message may describe an emergency. Please contact local emergency "
                "services or go to the nearest emergency department now. Do not wait for "
                "an online assistant to assess these symptoms.",
                "Emergency safety guidance", "urgent_escalation"
            )

        medicine_recommendation = (
            "recommend a medicine", "recommend medicine", "which medicine should",
            "what medicine should", "best medicine for", "medicine for my",
            "which drug should", "what drug should", "prefer a medicine",
            "suggest a medicine", "suggest medicine"
        )
        if any(term in lowered for term in medicine_recommendation):
            return self._reply(
                "I cannot select or recommend a medicine for you. The right treatment "
                "depends on a clinician's diagnosis, examination, allergies, age, other "
                "medicines, pregnancy status where relevant, and kidney or liver function. "
                "I can explain medicines already listed in your records for discussion "
                "with your doctor or pharmacist.",
                "Clinical safety boundary", "prescribing_request"
            )

        if any(word in lowered for word in ("allergy", "allergic")):
            allergies = self._as_list(patient_record.get("allergies", []))
            answer = (
                "Your profile records these allergies: " + ", ".join(allergies) + "."
                if allergies else
                "I cannot see allergy details saved in your profile. This does not mean "
                "you have no allergies. Please update your profile and confirm allergies "
                "with your care team."
            )
            return self._reply(answer, "Patient profile", "allergies")

        education_intents = (
            "what is", "what are", "used for", "side effect", "side effects",
            "warning", "warnings", "explain", "tell me about", "what does",
            "how does", "purpose of"
        )
        non_education_intents = (
            "dose", "dosage", "how much", "frequency", "how often",
            "interaction", "interact", "together", "combination",
            "disease", "diagnos", "condition", "illness", "allergy", "allergic"
        )
        if (
            any(term in lowered for term in education_intents)
            and not any(term in lowered for term in non_education_intents)
            and medicines
        ):
            return self._medicine_education(question, medicines)

        if any(word in lowered for word in ("interaction", "interact", "together", "combination")):
            result = self._interaction_data(assessment)
            interactions = result.get("interactions", []) if isinstance(result, dict) else []
            recorded = [
                item for item in interactions
                if isinstance(item, dict) and item.get("status") == "interaction_recorded"
            ]
            unknown = [
                item for item in interactions
                if isinstance(item, dict) and item.get("status") != "interaction_recorded"
            ]
            lines = []
            for item in recorded:
                lines.append(
                    f"{item.get('medicine_a', 'Medicine A')} + "
                    f"{item.get('medicine_b', 'Medicine B')}: recorded interaction "
                    f"(severity: {item.get('severity', 'not specified')})."
                )
            for item in unknown:
                lines.append(
                    f"{item.get('medicine_a', 'Medicine A')} + "
                    f"{item.get('medicine_b', 'Medicine B')}: interaction evidence "
                    "is unknown or unavailable."
                )
            if lines:
                answer = "The latest saved medication assessment reports: " + " ".join(lines)
            elif len(names) >= 2:
                answer = (
                    "Your saved assessment does not show a recorded interaction finding "
                    "for the medicines listed (" + ", ".join(names) + "). This is not proof "
                    "that they are safe together. Ask your doctor or pharmacist to verify "
                    "the complete medication list and current clinical evidence."
                )
            else:
                answer = (
                    "I do not have enough saved medication information to assess a drug "
                    "combination. Add the complete current medicine list and ask your "
                    "doctor or pharmacist to check it. No finding must not be interpreted "
                    "as proof of safety."
                )
            return self._reply(answer, "Latest saved medication assessment", "drug_interactions")

        if any(word in lowered for word in (
            "dose", "dosage", "how much", "when should", "frequency", "how often"
        )):
            details = []
            for item in medicines:
                name = item.get("medicine_name") or item.get("name")
                dosage = item.get("dosage")
                frequency = item.get("frequency")
                duration = item.get("duration")
                if dosage or frequency or duration:
                    detail = f"{name}: {dosage or 'dose not extracted'}"
                    if frequency:
                        detail += f"; frequency: {frequency}"
                    if duration:
                        detail += f"; duration: {duration}"
                    details.append(detail)
            answer = (
                "The uploaded records appear to contain: " + "; ".join(details) +
                ". Please compare these extracted details with the original prescription; "
                "document extraction can be wrong. Do not change your dose based on this summary."
                if details else
                "I cannot find a dose or schedule in the saved records. Please check the "
                "original prescription or ask your pharmacist or doctor. Do not guess or "
                "change a dose."
            )
            label_references = self._dosage_label_references(medicines)
            if label_references:
                answer += (
                    " General product-label reference (not an individualized dose "
                    "or a replacement for the prescription): "
                    + " ".join(label_references)
                )
            answer += (
                " Label information can vary by product, strength and formulation. "
                "A clinician or pharmacist must verify the exact product and patient context."
            )
            return self._reply(
                answer,
                "Extracted prescription details and general openFDA/DailyMed label references",
                "dosage_information"
            )

        if any(word in lowered for word in (
            "disease", "diagnos", "what condition", "what illness", "do i have"
        )):
            conditions = self._documented_conditions(patient_record)
            if conditions:
                answer = (
                    "Your saved profile or extracted documents mention: "
                    + "; ".join(conditions)
                    + ". These are recorded statements, not a diagnosis made by this assistant. "
                    "Please ask your clinician to confirm their accuracy and current status."
                )
            else:
                answer = (
                    "I cannot identify or diagnose a disease from this chat. No confirmed "
                    "condition is clearly recorded in the information I can access. A clinician "
                    "must assess symptoms, examination findings and appropriate tests. If you "
                    "describe symptoms, I can help explain general information and when to seek care."
                )
            return self._reply(answer, "Patient profile and extracted clinical information", "documented_conditions")

        if any(word in lowered for word in ("medicine", "medication", "drug", "tablet", "prescription")):
            categorized = {
                "active": [],
                "historical": [],
                "discontinued": [],
                "unverified": []
            }
            for item in medicines:
                status = item.get("status", "unverified")
                if status not in categorized:
                    status = "unverified"
                categorized[status].append(
                    item.get("medicine_name") or item.get("name")
                )

            if names:
                parts = []
                for status in ("active", "historical", "discontinued", "unverified"):
                    values = [name for name in categorized[status] if name]
                    if values:
                        parts.append(
                            f"{status.title()}: " + ", ".join(values)
                        )
                answer = (
                    "Medicines visible in your saved records are separated by "
                    "recorded status. " + "; ".join(parts)
                    + ". Statuses are not confirmed clinical facts until a "
                    "qualified clinician reviews the original records."
                )
            else:
                answer = (
                    "I cannot find medicine names in your saved records yet. "
                    "Upload a prescription or ask your care team to update "
                    "your medication list."
                )
            return self._reply(
                answer,
                "Patient records and medication assessment",
                "medication_list",
                {"mentioned_medicines": names}
            )

        if any(word in lowered for word in ("history", "condition", "medical record", "report")):
            history = patient_record.get("medical_history") or "No medical history is saved in your profile."
            return self._reply(
                "Here is the medical history currently saved in your profile: " + str(history),
                "Patient profile", "medical_history"
            )

        return self._reply(
            "I can explain medicines and dose details extracted from your records, recorded "
            "allergies, saved medical history, documented conditions and drug-interaction "
            "findings from your latest assessment. You can ask: “Which medicines are recorded?”, "
            "“What dose was extracted?”, “What interaction findings were saved?”, or "
            "“What conditions are documented?”. I cannot diagnose disease, prescribe, select "
            "a medicine, or confirm that a drug combination is safe.",
            "HN-MediGuard patient assistant", "general"
        )


    def answer(self, question, patient_record, conversation_history=None):
        """Use a local language model to explain verified application facts."""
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
                audience="patient"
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
                "The language model rewrites verified application findings; "
                "it does not determine medication interactions or dosage."
                if explanation else
                "The evidence-grounded application response was used because "
                "the local language model was not configured or unavailable."
            ),
            "clinical_review_required": True
        }
        return response
