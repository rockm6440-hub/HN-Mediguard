import json
from pathlib import Path

source = Path("data/raw/openfda/label_research.json")
output = Path("data/processed/openfda_label_evidence.json")
output.parent.mkdir(parents=True, exist_ok=True)

data = json.loads(source.read_text(encoding="utf-8"))
records = data.get("results", [])

sections = [
    "active_ingredient",
    "indications_and_usage",
    "dosage_and_administration",
    "warnings",
    "boxed_warning",
    "contraindications",
    "do_not_use",
    "drug_interactions",
    "adverse_reactions",
    "stop_use",
    "pregnancy_or_breast_feeding",
    "purpose",
]

processed = []

for record in records:
    metadata = record.get("openfda", {})

    item = {
        "source": "openFDA",
        "label_id": record.get("id"),
        "set_id": record.get("set_id"),
        "effective_time": record.get("effective_time"),
        "version": record.get("version"),
        "brand_names": metadata.get("brand_name", []),
        "generic_names": metadata.get("generic_name", []),
        "substances": metadata.get("substance_name", []),
        "manufacturer": metadata.get("manufacturer_name", []),
        "sections": {}
    }

    for section in sections:
        value = record.get(section)
        if value:
            item["sections"][section] = value

    if item["sections"]:
        processed.append(item)

output.write_text(
    json.dumps(processed, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("Source records:", len(records))
print("Processed labels:", len(processed))
print("Saved:", output)

for section in sections:
    count = sum(section in x["sections"] for x in processed)
    if count:
        print(f"{section}: {count}")
