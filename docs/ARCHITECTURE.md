# HN-MediGuard architecture

## Runtime boundaries

- **React frontend:** role-based patient, doctor and administrator workspaces.
- **Flask API:** authentication, authorization, patient records, doctor review,
  administrator management and medication assessment endpoints.
- **SQLite:** users, profiles, assignments, records, assessments and audit logs.
- **AI and evidence services:** document parsing, clinical NLP, RxNorm
  normalization, DDInter interaction evidence, reference datasets and optional
  local language-model rewriting.
- **Conversation context:** bounded, patient-scoped messages stored in SQLite
  for patient and doctor assistants.
- **Private document storage:** files are saved under Flask's instance directory
  with UUID names and a validated MIME type.

## Authentication and authorization

The Flask session contains only the authenticated user ID and role. Every
state-changing request requires an `X-CSRF-Token` value issued by
`GET /api/auth/csrf`. Routes independently verify active account status and
role. Doctor routes also require approved doctor status and assignment to the
target patient.

The frontend obtains a CSRF token before unsafe requests. Login rotates the
session and issues a fresh token.

## Patient document workflow

1. The patient uploads PDF, DOCX, PNG, JPG or WEBP.
2. The backend validates extension, signature and size.
3. PyMuPDF/Pillow/Tesseract extracts PDF/image text; DOCX XML text is read
   directly.
4. The medicine parser preserves source text and extracts strength, dosage and
   frequency candidates.
5. Clinical NLP and medication assessment produce structured evidence.
6. The record stores exact extracted text, structured JSON and the private
   original file.
7. The patient compares the exact text with the original and explicitly marks
   extraction as reviewed.
8. A qualified clinician separately reviews the record.

Extraction metadata includes source page, extraction method and actual OCR
confidence when Tesseract supplies it. Native PDF text is not assigned a
fabricated confidence. PDF pages, image dimensions and DOCX archive sizes are
bounded.

## Medication safety workflow

RxNorm normalizes medicine names to ingredients. DDInter evidence is checked
only for resolved ingredient pairs. Unmatched medicines remain visible.
Missing evidence is reported as unknown and does not establish safety.

The assessment engine adds unresolved-medicine, duplicate-ingredient and
allergy findings. The explainability and visualization layers preserve source,
severity, uncertainty and clinical-review requirements.

Medication reconciliation keeps active, historical, discontinued and
unverified entries separate. Only active and unverified entries are eligible for
the current-pair interaction assessment. Historical/discontinued status remains
a review aid until a clinician confirms it.

## AI assistant boundary

The patient assistant first constructs a deterministic answer from saved
patient records, assessment findings and local evidence datasets. An optional
local OpenAI-compatible model may rewrite that answer in plain language.

The model receives the verified response as the complete factual boundary.
It cannot make a diagnosis, prescribe, add an interaction, recommend a dose or
change treatment. If the model is unavailable, the deterministic answer is
returned unchanged.

Patient and doctor conversations use separate assistant roles and separate
conversation rows. A doctor can load context only for an assigned patient.
The patient can load only their own context. History is capped at 12 messages.

## Laboratory trends

The patient laboratory-trends endpoint reads only numeric laboratory values
from that patient's saved structured records. Values are grouped by label and
unit. The frontend chart is informational only and does not interpret normal
ranges or diagnose disease.

## Audit and monitoring

Audit events record actor ID/role, action, target type/ID, generic details and
the request IP. The administrator workspace exposes operational counts and the
latest audit events. Patient and clinical data are not written to audit details.

## Database migrations

`init_db()` creates tables without deleting existing data and adds missing
columns for older SQLite databases. The database path is configurable through
`DATABASE_PATH`. Back up the database and private document directory before
upgrading a deployment.
