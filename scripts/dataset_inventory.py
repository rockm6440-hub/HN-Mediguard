from pathlib import Path
import csv
import json
import zipfile
import xml.etree.ElementTree as ET

ROOTS = [
    Path("data/raw"),
    Path("data/processed"),
    Path("data/training"),
    Path("data/testing")
]

for root in ROOTS:
    print(f"\n{'=' * 65}")
    print("DIRECTORY:", root)

    if not root.exists():
        print("NOT FOUND")
        continue

    files = sorted(p for p in root.rglob("*") if p.is_file())

    if not files:
        print("No files")
        continue

    for path in files:
        print(f"\nFILE: {path} | SIZE: {path.stat().st_size / 1024 / 1024:.2f} MB")

        try:
            if path.suffix.lower() == ".csv":
                with path.open(encoding="utf-8-sig", newline="") as f:
                    reader = csv.reader(f)
                    header = next(reader, [])
                    count = sum(1 for _ in reader)
                print("COLUMNS:", header)
                print("DATA ROWS:", count)

            elif path.suffix.lower() == ".json":
                with path.open(encoding="utf-8") as f:
                    obj = json.load(f)
                if isinstance(obj, dict):
                    print("TOP-LEVEL KEYS:", list(obj.keys())[:15])
                    for key, value in obj.items():
                        if isinstance(value, list):
                            print("RECORD LIST:", key, "COUNT:", len(value))
                            break
                elif isinstance(obj, list):
                    print("RECORD COUNT:", len(obj))

            elif path.suffix.lower() == ".zip":
                with zipfile.ZipFile(path) as z:
                    members = z.namelist()
                    print("ARCHIVE FILE COUNT:", len(members))
                    for name in members[:12]:
                        print(" ", name)

            elif path.suffix.lower() == ".xml":
                for event, elem in ET.iterparse(path, events=("start",)):
                    print("XML ROOT:", elem.tag)
                    break

        except Exception as error:
            print("INSPECTION ERROR:", type(error).__name__, str(error)[:200])
