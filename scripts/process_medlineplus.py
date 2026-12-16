import zipfile
import json
import xml.etree.ElementTree as ET
from pathlib import Path

archive = Path("data/raw/medlineplus/medlineplus_topics.zip")
output = Path("data/processed/medlineplus_topics.json")

records = []

with zipfile.ZipFile(archive) as z:
    xml_file = next(
        name for name in z.namelist()
        if name.lower().endswith(".xml")
    )
    with z.open(xml_file) as stream:
        root = ET.parse(stream).getroot()

for topic in root.findall(".//health-topic"):
    def value(tag):
        element = topic.find(tag)
        return "".join(element.itertext()).strip() if element is not None else ""

    records.append({
        "title": topic.get("title", ""),
        "url": topic.get("url", ""),
        "language": topic.get("language", ""),
        "summary": value("full-summary"),
        "also_called": [
            "".join(item.itertext()).strip()
            for item in topic.findall("./also-called")
        ],
        "related_topics": [
            item.get("title", "")
            for item in topic.findall("./related-topic")
        ]
    })

output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(
    json.dumps(records, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("MedlinePlus topics processed:", len(records))
print("Topics with summaries:", sum(bool(x["summary"]) for x in records))
print("Output:", output)
