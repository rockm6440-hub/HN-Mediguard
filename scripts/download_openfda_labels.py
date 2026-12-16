import json
import time
import urllib.request
from pathlib import Path

output = Path("data/raw/openfda")
output.mkdir(parents=True, exist_ok=True)

url = "https://api.fda.gov/drug/label.json?limit=100"

records = []
skip = 0
pages = 10

for page in range(pages):
    request_url = f"{url}&skip={skip}"
    request = urllib.request.Request(
        request_url,
        headers={"User-Agent": "HN-MediGuard-Research/1.0"}
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))

        batch = data.get("results", [])
        if not batch:
            break

        records.extend(batch)
        skip += len(batch)
        print("Retrieved records:", len(records))
        time.sleep(0.3)

    except Exception as error:
        print("Download stopped:", error)
        break

path = output / "label_research.json"
path.write_text(
    json.dumps({"results": records}, indent=2),
    encoding="utf-8"
)

print("Saved:", path)
print("Total records:", len(records))
