
from app.ai.drug_interactions.engine import DrugInteractionEngine


class MedicationAssessmentEngine:

    def __init__(self):
        self.interaction_engine = DrugInteractionEngine()

    def assess(self, medications, patient=None):

        patient = patient or {}
        medications = medications or []

        if isinstance(medications, str):
            medications = [medications]

        interaction_result = (
            self.interaction_engine.check_interactions(medications)
        )

        normalization = interaction_result["normalization_results"]

        raw_allergies = patient.get("allergies", [])
        if isinstance(raw_allergies, str):
            raw_allergies = [
                item.strip() for item in raw_allergies.split(",")
                if item.strip()
            ]
        allergies = {
            str(item).strip().casefold()
            for item in raw_allergies
            if str(item).strip()
        }

        findings = []
        seen_ingredients = {}

        unresolved_statuses = {
            "unresolved",
            "unmatched",
            "ambiguous",
            "ingredient_unresolved"
        }

        # Verify medicine identity and ingredient information.
        for medicine in normalization:

            if medicine.get("status") in unresolved_statuses:
                findings.append({
                    "type": "unresolved_medicine",
                    "medicine": medicine.get("input"),
                    "severity": "Unknown",
                    "message": (
                        "This medicine could not be reliably identified. "
                        "Manual verification is required."
                    )
                })
                continue

            ingredients = medicine.get("ingredients", [])

            if not ingredients:
                findings.append({
                    "type": "unresolved_medicine",
                    "medicine": medicine.get("input"),
                    "severity": "Unknown",
                    "message": (
                        "No verified ingredient information is available. "
                        "Manual verification is required."
                    )
                })
                continue

            for ingredient_record in ingredients:

                # Support both dictionary and string formats.
                if isinstance(ingredient_record, dict):
                    ingredient = str(
                        ingredient_record.get("name", "")
                    ).strip().casefold()
                else:
                    ingredient = str(
                        ingredient_record
                    ).strip().casefold()

                if not ingredient:
                    continue

                # Detect duplicate ingredients.
                if ingredient in seen_ingredients:
                    findings.append({
                        "type": "duplicate_ingredient",
                        "medicine": medicine["input"],
                        "related_medicine": seen_ingredients[ingredient],
                        "ingredient": ingredient,
                        "severity": "Review",
                        "message": (
                            "Two medication entries resolve to the same "
                            "ingredient. Verify whether this duplication "
                            "is intentional."
                        )
                    })
                else:
                    seen_ingredients[ingredient] = medicine["input"]

                # Check recorded allergies.
                if ingredient in allergies:
                    findings.append({
                        "type": "allergy_match",
                        "medicine": medicine["input"],
                        "ingredient": ingredient,
                        "severity": "High",
                        "message": (
                            "A possible match with a recorded allergy "
                            "requires immediate clinician review."
                        )
                    })

        # Include drug interaction evidence.
        for interaction in interaction_result["interactions"]:

            if interaction["status"] == "interaction_recorded":
                findings.append({
                    "type": "drug_interaction",
                    "medicine_a": interaction["medicine_a"],
                    "medicine_b": interaction["medicine_b"],
                    "severity": interaction["severity"],
                    "evidence_source": "DDInter",
                    "message": (
                        "A drug interaction record was found. "
                        "A clinician must review the evidence."
                    )
                })

            else:
                findings.append({
                    "type": "unknown_interaction",
                    "medicine_a": interaction["medicine_a"],
                    "medicine_b": interaction["medicine_b"],
                    "severity": "Unknown",
                    "message": (
                        "No matching interaction record was found. "
                        "This does not establish that the combination "
                        "is safe."
                    )
                })

        # Identify missing patient information.
        missing_information = []

        if not patient.get("allergies"):
            missing_information.append("Allergy information")

        if not patient.get("medical_history"):
            missing_information.append("Medical history")

        if not patient.get("date_of_birth"):
            missing_information.append("Date of birth")

        review_required = (
            interaction_result["clinical_review_required"]
            or bool(findings)
            or bool(missing_information)
        )

        return {
            "assessment_status": "completed",
            "medications": medications,
            "patient_information_available": {
                "allergies": bool(patient.get("allergies")),
                "medical_history": bool(patient.get("medical_history")),
                "date_of_birth": bool(patient.get("date_of_birth"))
            },
            "missing_information": missing_information,
            "interaction_assessment": interaction_result,
            "findings": findings,
            "finding_count": len(findings),
            "clinical_review_required": review_required,
            "explanation": (
                "This assessment organizes available medication "
                "evidence and patient information for clinical review. "
                "It does not diagnose, prescribe, or independently "
                "determine medication safety."
            )
        }
