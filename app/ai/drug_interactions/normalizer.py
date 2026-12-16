from functools import lru_cache
import zipfile
import re
from collections import defaultdict


class RxNormNormalizer:

    def __init__(self, zip_path="data/raw/rxnorm/RxNorm_prescribable.zip"):
        self.zip_path = zip_path
        self.name_to_ids = defaultdict(set)
        self.id_to_name = {}
        self.id_to_type = {}
        self.relationships = defaultdict(set)
        self._load()

    @staticmethod
    def clean(name):
        return re.sub(
            r"\s+", " ", str(name).strip().casefold()
        )

    def _load(self):

        with zipfile.ZipFile(self.zip_path) as archive:

            with archive.open("rrf/RXNCONSO.RRF") as file:

                for raw in file:
                    f = raw.decode("utf-8").rstrip("\r\n").split("|")

                    if len(f) < 17:
                        continue

                    cui, language, source, tty, name, suppressed = (
                        f[0], f[1], f[11], f[12], f[14], f[16]
                    )

                    if (
                        source not in {"RXNORM", "MTHSPL"}
                        or language != "ENG"
                        or suppressed == "Y"
                        or not name.strip()
                    ):
                        continue

                    if source == "RXNORM":
                        existing_type = self.id_to_type.get(cui)

                        # Preserve ingredient concept types.
                        if (
                            existing_type is None
                            or (
                                tty in {"IN", "PIN"}
                                and existing_type not in {"IN", "PIN"}
                            )
                        ):
                            self.id_to_name[cui] = name
                            self.id_to_type[cui] = tty

                    if (
                        source == "RXNORM"
                        and tty in {"IN", "PIN", "BN", "SY"}
                    ) or (
                        source == "MTHSPL"
                        and tty == "SU"
                    ):
                        self.name_to_ids[self.clean(name)].add(cui)

            with archive.open("rrf/RXNREL.RRF") as file:

                for raw in file:
                    f = raw.decode("utf-8").rstrip("\r\n").split("|")

                    if len(f) < 16 or f[10] != "RXNORM":
                        continue

                    source, target, rela = f[0], f[4], f[7]

                    if rela in {
                        "has_ingredient",
                        "ingredient_of",
                        "has_tradename",
                        "tradename_of"
                    }:
                        self.relationships[source].add((rela, target))

        print("RxNorm concepts loaded:", len(self.id_to_name))
        print("Medicine names indexed:", len(self.name_to_ids))

    def _ingredients(self, cui, visited=None):

        if visited is None:
            visited = set()

        if cui in visited:
            return set()

        visited.add(cui)

        # IN and PIN are already ingredient concepts.
        if self.id_to_type.get(cui) in {"IN", "PIN"}:
            return {cui}

        ingredients = set()

        for relation, target in self.relationships.get(cui, set()):

            if relation == "has_ingredient":
                ingredients.update(
                    self._ingredients(target, visited)
                )

            elif relation == "has_tradename":
                if self.id_to_type.get(target) in {"IN", "PIN"}:
                    ingredients.add(target)

        return ingredients

    def normalize(self, medicine):

        key = self.clean(medicine)
        ids = self.name_to_ids.get(key, set())

        valid_ids = {
            cui for cui in ids
            if cui in self.id_to_name
        }

        if len(valid_ids) != 1:
            return {
                "input": medicine,
                "status": (
                    "unmatched" if not valid_ids else "ambiguous"
                ),
                "rxcui": None,
                "canonical_name": None,
                "ingredients": [],
                "verification_required": True
            }

        cui = next(iter(valid_ids))
        ingredients = self._ingredients(cui)

        ingredient_records = [
            {
                "rxcui": ingredient_id,
                "name": self.id_to_name[ingredient_id]
            }
            for ingredient_id in sorted(ingredients)
        ]

        return {
            "input": medicine,
            "status": (
                "matched" if ingredient_records
                else "ingredient_unresolved"
            ),
            "rxcui": cui,
            "canonical_name": self.id_to_name[cui],
            "ingredients": ingredient_records,
            "verification_required": not bool(ingredient_records)
        }

    
@lru_cache(maxsize=1)
def get_rxnorm_normalizer():
    return RxNormNormalizer()


if __name__ == "__main__":

    normalizer = RxNormNormalizer()

    test_medicines = [
        "Metformin",
        "Amoxicillin",
        "Acetaminophen",
        "Paracetamol",
        "Abacavir",
        "Salbutamol",
        "Adrenaline",
        "Unknown medicine"
    ]

    for medicine in test_medicines:
        result = normalizer.normalize(medicine)

        print(
            medicine,
            "=>",
            result["status"],
            result["canonical_name"],
            result["ingredients"]
        )
