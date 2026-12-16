import json
import time
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

RAW = Path("data/raw/dailymed")
PROCESSED = Path("data/processed")
RAW.mkdir(parents=True, exist_ok=True)
PROCESSED.mkdir(parents=True, exist_ok=True)

BASE = "https://dailymed.nlm.nih.gov/dailymed/services/v2"
NS = {"hl7": "urn:hl7-org:v3"}

medicines = [
    "metformin",
    "lisinopril",
    "amoxicillin",
    "atorvastatin",
    "acetaminophen",
]

def fetch(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "HN-MediGuard-Research/1.0"}
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        return response.read()

def text_of(element):
    return " ".join(" ".join(element.itertext()).split())

records = []

for medicine in medicines:
    try:
        params = urllib.parse.urlencode({
            "drug_name": medicine,
            "name_type": "g",
            "pagesize": 1,
        })

        result = json.loads(
            fetch(f"{BASE}/spls.json?{params}")
        )

        labels = result.get("data", [])
        if not labels:
            print("No label found:", medicine)
            continue

        label = labels[0]
        set_id = label["setid"]

        xml_data = fetch(f"{BASE}/spls/{set_id}.xml")
        (RAW / f"{medicine}_{set_id}.xml").write_bytes(xml_data)

        root = ET.fromstring(xml_data)
        title_element = root.find("hl7:title", NS)

        sections = []

        for section in root.findall(".//hl7:section", NS):
            code = section.find("hl7:code", NS)
            heading = section.find("hl7:title", NS)

            sections.append({
                "code": code.get("code") if code is not None else None,
                "title": text_of(heading) if heading is not None else "",
                "text": text_of(section),
            })

        records.append({
            "source": "DailyMed",
            "medicine_searched": medicine,
            "set_id": set_id,
            "published_date": label.get("published_date"),
            "spl_version": label.get("spl_version"),
            "label_title": (
                text_of(title_element)
                if title_element is not None else label.get("title")
            ),
            "sections": sections,
        })

        print(
            "Processed:", medicine,
            "| Sections:", len(sections),
            "| SET ID:", set_id
        )
        time.sleep(0.3)

    except Exception as error:
        print("Failed:", medicine, "|", error)

output = PROCESSED / "dailymed_label_evidence.json"
output.write_text(
    json.dumps(records, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\nTotal labels processed:", len(records))
print("Saved:", output)
