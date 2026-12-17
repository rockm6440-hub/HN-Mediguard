# HN-MediGuard

**An AI-assisted medical management and medication-safety decision-support system**

HN-MediGuard is a role-based healthcare management application that helps patients organize medical documents and understand recorded medication information, while helping assigned clinicians review patient records and potential medication risks.

> **Clinical safety notice:** HN-MediGuard is an academic decision-support application. It is not a medical device, does not provide a diagnosis or prescription, and must not be used to make treatment decisions without a qualified healthcare professional. A missing interaction record does not prove that a medicine combination is safe.

## Core capabilities

- Patient, doctor and administrator workspaces with role-based access.
- Patient profile, allergy and medical-history management.
- Prescription and medical-document upload (PDF, DOCX and supported image formats).
- Text extraction and structured medicine extraction from uploaded documents.
- Medication normalization and DDInter-based drug-interaction evidence.
- Medication assessment that flags unresolved medicines, possible duplicate ingredients, recorded allergy matches and interaction findings.
- Patient conversational assistant for saved medicines, extracted prescription instructions, allergies, documented conditions and evidence-backed medicine education.
- Reference information from local OpenFDA, DailyMed and MedlinePlus datasets.
- Doctor workflow for assigned-patient medication assessment, record viewing and review notes.
- Patient review of extracted text before it is marked as verified.
- Patient and doctor conversational assistants grounded in authorized records.
- Persisted, patient-scoped follow-up context with a 12-message bounded history.
- Doctor-facing clinical summary, interaction evidence and missing-information explanations.
- Source-page tracking and actual OCR confidence when Tesseract provides it.
- Laboratory-value extraction and patient-scoped laboratory trend charts.
- Historical, discontinued, active and unverified medication reconciliation.
- Administrator account-status controls, system counts and audit-log review.
- CSRF-protected state-changing API requests and private, UUID-named document storage.
- Visual severity summaries for medication-assessment evidence.

## Architecture

- **Frontend:** React, TypeScript, Vite, Tailwind CSS and Recharts.
- **Backend:** Python 3.11+ and Flask.
- **Persistence:** SQLite, initialized with non-destructive schema updates.
- **Document processing:** PyMuPDF, Pillow and Tesseract OCR through pytesseract.
- **Medication safety:** RxNorm normalization and DDInter interaction evidence.
- **Reference evidence:** OpenFDA labeling, DailyMed labeling and MedlinePlus patient-education topics.

The conversational assistants are intentionally deterministic and evidence-grounded.
They are not represented as general-purpose diagnostic models. Symptom-based
disease diagnosis, autonomous medicine selection and individualized dose
calculation are outside the supported scope.

## Run in GitHub Codespaces

### 1. Configure Python

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Install Tesseract OCR if it is not already available in the environment:

```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr
```

### 2. Configure environment

```bash
cp .env.example .env
```

Set a unique, long `SECRET_KEY` in `.env`. Keep `.env`, database files and patient documents private. For production, set `COOKIE_SECURE=true` behind HTTPS and configure a persistent private document-storage location.

### 3. Start the backend

```bash
python -u run.py
```

The API runs on port 5000. Health checks:

- `GET /`
- `GET /health`
- `GET /db-health`

The Flask application creates the SQLite schema and non-destructive migrations on
startup. The default database is `instance/mediguard.db`; set `DATABASE_PATH` to
use a private persistent location in a deployment.

### 4. Start the frontend in a second terminal

```bash
cd frontend
npm ci
npm run dev -- --host 0.0.0.0
```

Open the forwarded frontend port shown in the Codespaces **Ports** tab.

## Tests and production build

From the repository root:

```bash
python -m compileall -q app
python -m pytest -q
cd frontend
npm ci
npm run build
npm run lint
```

The test suite covers authentication and role boundaries, CSRF enforcement,
administrator decisions/status controls, medication interaction evidence,
document extraction, patient record verification and the optional AI fallback.
It also covers patient/doctor conversation isolation, follow-up context,
historical medication reconciliation, source-page tracking and laboratory
trend scoping.

GitHub Actions runs the backend test suite and frontend production build for pushes and pull requests to the configured branches.

## Dataset and evidence handling

The repository contains local processed datasets for DDInter, OpenFDA, DailyMed and MedlinePlus. Each evidence result should be interpreted in the context of its source, medicine identity, product formulation, label date and completeness. A text match is not a clinical conclusion. Verify the exact active ingredient and product before relying on a label.

Do not add identifiable patient records, credentials, API keys, or private clinical data to Git. Use synthetic records for demonstrations and academic evaluation.

## Synthetic demonstration guide

Use only fictional identities and synthetic clinical values:

1. Register a patient account and approve it from the administrator workspace.
2. Register a doctor account and approve it as an administrator.
3. Assign the synthetic patient to the synthetic doctor.
4. Upload a synthetic PDF, DOCX or image containing a clearly fictional prescription.
5. Open the patient record, compare the exact extracted text with the original
   document, and mark the extraction as reviewed.
6. In the doctor workspace, review the assigned patient, records and medication
   assessment. Confirm that unresolved medicines remain visible and that
   missing evidence is not presented as safety.
7. Use the administrator `System & Audit` workspace to verify operational counts
   and audit events.

Do not use real patient identifiers, real prescriptions or live clinical records
for this academic demonstration.

## Important limitations before real-world use

- Drug-interaction datasets can be incomplete, delayed or unable to resolve a brand name or formulation. Unmatched medicines must remain explicitly unresolved.
- Extracted medicine names, strengths, dosage instructions and durations can contain OCR or parsing errors. Always compare them with the original document.
- General product-label information is not a patient-specific dose recommendation. Individual dosing may depend on indication, formulation, age, weight, kidney and liver function, pregnancy status and other clinical factors.
- The assistant reports documented conditions; it does not diagnose disease from symptoms.
- Medicine choice and treatment changes remain decisions for qualified clinicians.
- Passing software tests does not establish clinical validity, safety, regulatory compliance or fitness for clinical deployment.
- DOCX extraction reads Word-processing XML text. It does not perform OCR for
  images embedded in DOCX files.
- PDF and image OCR are limited to 50 PDF pages and a 50-million-pixel image.
  DOCX archive entry count and uncompressed size are also limited.
- OCR confidence is reported only when Tesseract supplies an actual confidence
  value. Native-text PDF extraction is labeled as native text, not assigned a
  fabricated numeric confidence.
- Medication status is an extraction/reconciliation aid. An unverified status
  must not be interpreted as current or discontinued without clinician review.
- A patient extraction review confirms that the patient compared the text with
  the original document; it is not a clinical validation or a doctor approval.

## Academic evaluation and validation

For a defensible evaluation, report software verification separately from clinical validation:

1. Unit and integration tests for authentication, role access, document handling, medicine extraction and medication-safety logic.
2. Curated reference cases with expected medicine normalization and interaction findings.
3. Metrics for medicine-name extraction, normalization coverage, interaction sensitivity/precision and unresolved-case handling.
4. Human review of evidence traceability, dosage extraction and patient-facing explanations by qualified clinicians or pharmacists.
5. Security, privacy, usability and failure-mode evaluation using synthetic or properly governed data.

Do not describe the system as clinically validated until an appropriately designed independent clinical evaluation has been completed.

## Optional local MedGemma gateway

The patient assistant is fully functional without a model server. It uses
deterministic, evidence-grounded responses and falls back immediately when
`MEDIGUARD_LLM_BASE_URL` is empty.

When configured, the optional OpenAI-compatible gateway may rewrite an already
grounded response using `google/medgemma-1.5-4b-it` or another selected model.
The model receives the verified application response as a factual boundary and
may not add diagnoses, interactions, dosage advice or treatment
recommendations. Model errors are intentionally silent to the patient because
the grounded response remains available.

The repository does not include a running MedGemma server or a credentialed
inference endpoint. The optional gateway is therefore not claimed to have been
validated against live MedGemma inference in this environment.

## Repository

[HN-MediGuard on GitHub](https://github.com/rockm6440-hub/HN-Mediguard)
