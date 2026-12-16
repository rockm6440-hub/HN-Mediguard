class MedicationExplainer:

    def explain(self, assessment):

        explanations = []

        for finding in assessment.get("findings", []):

            kind = finding.get("type", "unknown")
            severity = finding.get("severity", "Unknown")

            if kind == "drug_interaction":
                message = (
                    f"A recorded interaction was found between "
                    f"{finding.get('medicine_a')} and "
                    f"{finding.get('medicine_b')}. "
                    "A clinician must review the interaction evidence."
                )

            elif kind == "allergy_match":
                message = (
                    f"{finding.get('medicine')} may match a recorded "
                    f"allergy involving {finding.get('ingredient')}. "
                    "Immediate clinician review is required."
                )

            elif kind == "duplicate_ingredient":
                message = (
                    f"{finding.get('medicine')} and "
                    f"{finding.get('related_medicine')} may contain "
                    "the same ingredient. Verify whether this is intentional."
                )

            elif kind == "unresolved_medicine":
                message = (
                    f"{finding.get('medicine')} could not be reliably "
                    "identified. Manual verification is required."
                )

            else:
                message = finding.get(
                    "message", "This finding requires clinical review."
                )

            explanations.append({
                "finding_type": kind,
                "severity": severity,
                "explanation": message,
                "evidence_source": finding.get("evidence_source"),
                "clinical_review_required": True
            })

        return {
            "explanations": explanations,
            "finding_count": len(explanations),
            "clinical_review_required": True,
            "disclaimer": (
                "These explanations support clinical review and "
                "are not independent medical decisions."
            )
        }
