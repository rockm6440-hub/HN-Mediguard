import pandas as pd
import glob
import os
import json
import zipfile

print("========== HN-MEDIGUARD DATA AUDIT ==========")

# DDInter audit
files = glob.glob("data/raw/ddi/*.csv")
frames = [pd.read_csv(f) for f in files]
ddi = pd.concat(frames, ignore_index=True)

print("\nDDINTER")
print("Files:", len(files))
print("Total records:", len(ddi))
print("Columns:", list(ddi.columns))
print("\nSeverity:")
print(ddi["Level"].value_counts(dropna=False))
print("\nMissing values:")
print(ddi.isna().sum())
print("\nExact duplicate rows:", ddi.duplicated().sum())

a = ddi["DDInterID_A"].astype(str)
b = ddi["DDInterID_B"].astype(str)
pair = pd.DataFrame({"A": a, "B": b})
pair["canonical"] = pair.apply(
    lambda r: tuple(sorted((r["A"], r["B"])),), axis=1
)
print("Unique unordered pairs:", pair["canonical"].nunique())
print("Repeated unordered pair records:",
      len(pair) - pair["canonical"].nunique())

# Other dataset files
for root, _, names in os.walk("data/raw"):
    for name in names:
        path = os.path.join(root, name)
        print(f"\nFILE: {path} | SIZE: {os.path.getsize(path)/1024/1024:.2f} MB")

        if name.endswith(".json"):
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                print("JSON records:", len(data.get("results", []))
                      if isinstance(data, dict) else len(data))
            except Exception as e:
                print("JSON inspection error:", e)

        elif name.endswith(".zip"):
            try:
                with zipfile.ZipFile(path) as z:
                    print("ZIP files:", len(z.namelist()))
                    print("Sample contents:", z.namelist()[:10])
            except Exception as e:
                print("ZIP inspection error:", e)

os.makedirs("docs", exist_ok=True)
with open("docs/DATASET_AUDIT_REPORT.md", "w") as f:
    f.write("# HN-MediGuard Dataset Audit\n\n")
    f.write(f"- DDInter files: {len(files)}\n")
    f.write(f"- DDInter records: {len(ddi)}\n")
    f.write(f"- Exact duplicate rows: {ddi.duplicated().sum()}\n")
    f.write(f"- Unique unordered pairs: {pair['canonical'].nunique()}\n\n")
    f.write("## Severity distribution\n\n")
    f.write(ddi["Level"].value_counts().to_string())

print("\nAudit report created: docs/DATASET_AUDIT_REPORT.md")
