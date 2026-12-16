import json
import joblib
import pandas as pd

from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix
)
from sklearn.pipeline import Pipeline

DATA_DIR = Path("data/raw/ddi")
files = sorted(DATA_DIR.glob("ddinter_downloads_code_*.csv"))

if not files:
    raise FileNotFoundError("DDInter CSV files not found.")

df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)

required = ["DDInterID_A", "Drug_A", "DDInterID_B", "Drug_B", "Level"]
if not all(c in df.columns for c in required):
    raise ValueError("Unexpected DDInter columns.")

# Canonicalize unordered medicine pairs.
df["pair_key"] = df.apply(
    lambda r: "|".join(sorted([
        str(r["DDInterID_A"]),
        str(r["DDInterID_B"])
    ])),
    axis=1
)

# Exclude conflicting pairs and Unknown labels.
conflicts = df.groupby("pair_key")["Level"].nunique()
valid_keys = conflicts[conflicts == 1].index

df = df[df["pair_key"].isin(valid_keys)].copy()
df = df[df["Level"].isin(["Major", "Moderate", "Minor"])]

# Create order-independent medicine-pair text.
df["pair_text"] = df.apply(
    lambda r: " ".join(sorted([
        str(r["Drug_A"]).lower(),
        str(r["Drug_B"]).lower()
    ])),
    axis=1
)

df = df.drop_duplicates("pair_key")

X = df["pair_text"]
y = df["Level"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

model = Pipeline([
    ("tfidf", TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(2, 5),
        min_df=2
    )),
    ("classifier", LogisticRegression(
        max_iter=2000,
        class_weight="balanced"
    ))
])

print("Training records:", len(X_train))
print("Testing records:", len(X_test))
print("\nTraining model...")

model.fit(X_train, y_train)
predictions = model.predict(X_test)

report = classification_report(
    y_test, predictions, output_dict=True, zero_division=0
)

metrics = {
    "model": "DDInter severity classification baseline",
    "dataset": "DDInter",
    "labels": ["Major", "Moderate", "Minor"],
    "unknown_records_excluded": True,
    "conflicting_pairs_excluded": True,
    "train_records": len(X_train),
    "test_records": len(X_test),
    "accuracy": accuracy_score(y_test, predictions),
    "macro_f1": f1_score(y_test, predictions, average="macro"),
    "classification_report": report,
    "confusion_matrix": confusion_matrix(
        y_test, predictions,
        labels=["Major", "Moderate", "Minor"]
    ).tolist()
}

Path("models").mkdir(exist_ok=True)
Path("reports").mkdir(exist_ok=True)

joblib.dump(model, "models/ddinter_severity_baseline.joblib")

with open("reports/ddinter_model_metrics.json", "w") as f:
    json.dump(metrics, f, indent=2)

print("\nAccuracy:", round(metrics["accuracy"], 4))
print("Macro F1:", round(metrics["macro_f1"], 4))
print("\nClassification report:")
print(classification_report(y_test, predictions, zero_division=0))
print("\nConfusion matrix (Major, Moderate, Minor):")
print(metrics["confusion_matrix"])

print("\nModel saved: models/ddinter_severity_baseline.joblib")
print("Metrics saved: reports/ddinter_model_metrics.json")
