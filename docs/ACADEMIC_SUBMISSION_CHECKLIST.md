# Academic Submission Checklist

## Source and branch

- [ ] Pull the latest `feature/complete-role-workspaces` branch.
- [ ] Confirm the working tree has no unintended changes.
- [ ] Record the exact commit SHA submitted.
- [ ] Do not include `.env`, database files, patient uploads, private data or backup ZIP files.

## Automated verification

- [ ] `python -m compileall -q app`
- [ ] `python -m pytest -q`
- [ ] `cd frontend && npm ci && npm run build`
- [ ] `npm run lint`
- [ ] GitHub Actions backend and frontend jobs both pass.

## Manual demonstration

- [ ] Register and sign in with synthetic patient, doctor and administrator accounts.
- [ ] Verify patient and doctor role restrictions.
- [ ] Upload a synthetic PDF and a supported image.
- [ ] Confirm extracted medicine details are compared with the original document.
- [ ] Ask the patient assistant about recorded medicines, allergies, dosage text, interactions and medicine education.
- [ ] Verify it refuses personalized prescribing and does not diagnose from symptoms.
- [ ] Confirm the doctor can assess a newly prescribed medicine against the assigned patient's recorded medicines.
- [ ] Confirm an unassigned doctor cannot access the patient.
- [ ] Open a stored document and save a review decision with notes.
- [ ] Confirm the assessment visualization and audit events.

## Report evidence

- [ ] Include architecture and data-flow diagrams.
- [ ] Describe dataset sources, versions, record counts and limitations.
- [ ] Include test commands and actual outputs from the final commit.
- [ ] Include genuine application screenshots from the final build.
- [ ] Explain that absent interaction evidence does not establish safety.
- [ ] Explain that label dosing information is not individualized dosing advice.
- [ ] Include the clinical safety and validation plan.
- [ ] Do not claim clinical validation without independent clinical evaluation.

## Final acceptance

Submit only after the latest automated checks are green and the manual demonstration has been completed. The academic submission can describe the implemented software and its measured test results; it must not claim readiness for unsupervised patient care.
