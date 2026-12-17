
import glob
import pandas as pd
from itertools import combinations, product

from app.ai.drug_interactions.normalizer import get_rxnorm_normalizer


class DrugInteractionEngine:

    def __init__(self, data_dir="data/raw/ddi", use_rxnorm=True):
        files = sorted(glob.glob(f"{data_dir}/*.csv"))

        if not files:
            raise FileNotFoundError("No DDInter CSV files found")

        self.normalizer = (
            get_rxnorm_normalizer() if use_rxnorm else None
        )

        self.data = pd.concat(
            [
                pd.read_csv(
                    file,
                    usecols=["Drug_A", "Drug_B", "Level"]
                )
                for file in files
            ],
            ignore_index=True
        )

        required = {"Drug_A", "Drug_B", "Level"}

        if not required.issubset(self.data.columns):
            raise ValueError("DDInter dataset has missing columns")

        self.data["Drug_A"] = (
            self.data["Drug_A"].astype(str).str.strip().str.casefold()
        )
        self.data["Drug_B"] = (
            self.data["Drug_B"].astype(str).str.strip().str.casefold()
        )
        self.data["Level"] = (
            self.data["Level"].astype(str).str.strip().str.title()
        )

        # Sort each medicine pair without creating a Pandas Series per row.
        pairs = self.data[["Drug_A", "Drug_B"]].to_numpy(dtype=str)
        pairs.sort(axis=1)
        self.data["pair"] = list(map(tuple, pairs))

        self.evidence = (
            self.data.groupby("pair")
            .agg(
                severity_labels=(
                    "Level", lambda values: sorted(set(values))
                ),
                evidence_count=("Level", "size")
            )
            .reset_index()
        )

        # Build the lookup directly from columns instead of iterrows().
        records = self.evidence[
            ["severity_labels", "evidence_count"]
        ].to_dict("records")

        self.lookup = dict(zip(self.evidence["pair"], records))

    def resolve_medicine(self, medicine):
        original = str(medicine).strip()

        if not original:
            return {
                "input": original,
                "status": "unresolved",
                "ingredients": [],
                "verification_required": True
            }

        if not self.normalizer:
            return {
                "input": original,
                "status": "not_checked",
                "ingredients": [original.casefold()],
                "verification_required": True
            }

        result = self.normalizer.normalize(original)
        ingredients = []

        if result.get("status") == "matched":
            for item in result.get("ingredients", []):
                if isinstance(item, dict):
                    name = item.get("name")
                else:
                    name = item

                if name:
                    ingredients.append(
                        str(name).strip().casefold()
                    )

        ingredients = list(dict.fromkeys(ingredients))

        matched = (
            result.get("status") == "matched"
            and bool(ingredients)
        )

        return {
            "input": original,
            "status": "matched" if matched else "unresolved",
            "rxcui": result.get("rxcui"),
            "canonical_name": result.get("canonical_name"),
            "ingredients": ingredients,
            "normalization_status": result.get("status"),
            "verification_required": not matched
        }

    def check_interactions(self, medications):
        if isinstance(medications, str):
            medications = [medications]

        if not medications:
            return {
                "medications_checked": [],
                "normalization_results": [],
                "resolved_medicine_count": 0,
                "pairs_checked": 0,
                "interactions": [],
                "unresolved_medicines": [],
                "clinical_review_required": True,
                "disclaimer": (
                    "No medication information was supplied. "
                    "Clinical review is required."
                )
            }

        resolved = [
            self.resolve_medicine(medicine)
            for medicine in medications
        ]

        valid = [
            item for item in resolved
            if item["status"] == "matched"
        ]

        unresolved = [
            item["input"] for item in resolved
            if item["status"] != "matched"
        ]

        interactions = []

        # Compare verified ingredient pairs.
        for first, second in combinations(valid, 2):
            for ingredient_a, ingredient_b in product(
                first["ingredients"],
                second["ingredients"]
            ):
                if ingredient_a == ingredient_b:
                    continue

                key = tuple(sorted((ingredient_a, ingredient_b)))
                record = self.lookup.get(key)

                if record is None:
                    interactions.append({
                        "medicine_a": first["input"],
                        "medicine_b": second["input"],
                        "ingredient_a": ingredient_a,
                        "ingredient_b": ingredient_b,
                        "status": "not_found_in_dataset",
                        "severity": "Unknown",
                        "source": "DDInter",
                        "clinical_review_required": True
                    })
                    continue

                labels = record["severity_labels"]
                conflict = len(labels) > 1

                interactions.append({
                    "medicine_a": first["input"],
                    "medicine_b": second["input"],
                    "ingredient_a": ingredient_a,
                    "ingredient_b": ingredient_b,
                    "status": "interaction_recorded",
                    "severity": (
                        labels[0] if not conflict else "Conflicting"
                    ),
                    "source": "DDInter",
                    "evidence_count": int(record["evidence_count"]),
                    "source_labels": labels,
                    "conflicting_evidence": conflict,
                    "clinical_review_required": True
                })

        review_required = (
            bool(unresolved)
            or any(
                item["clinical_review_required"]
                for item in interactions
            )
        )

        return {
            "medications_checked": [
                item["input"] for item in resolved
            ],
            "normalization_results": resolved,
            "resolved_medicine_count": len(valid),
            "unresolved_medicines": unresolved,
            "pairs_checked": len(interactions),
            "interactions": interactions,
            "clinical_review_required": review_required,
            "disclaimer": (
                "This evidence-based screening tool supports "
                "medication review. Missing database evidence does "
                "not establish that a combination is safe. "
                "It does not replace professional clinical judgment."
            )
        }


if __name__ == "__main__":
    import json

    engine = DrugInteractionEngine()

    result = engine.check_interactions([
        "Metformin",
        "Amoxicillin",
        "Unknown medicine"
    ])

    print(json.dumps(result, indent=2))
