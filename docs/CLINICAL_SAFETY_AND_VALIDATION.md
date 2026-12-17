# Clinical Safety, Verification and Validation

## Intended use

HN-MediGuard is an academic clinical decision-support and medical-record organization system. It helps organize patient-submitted records, surface medication-safety evidence and support a qualified clinician's review. It is not intended to autonomously diagnose, prescribe, or determine that a medicine combination is safe.

## Safety requirements

1. **Identity uncertainty:** If a medicine cannot be normalized to a verified ingredient, mark it unresolved and require manual verification.
2. **Interaction uncertainty:** A missing DDInter match is not evidence of no interaction or safety.
3. **Allergy uncertainty:** Compare recorded allergies to normalized ingredients, but do not treat an empty allergy field as confirmation that the patient has no allergies.
4. **Dosage extraction:** Display extracted instructions as document-derived text. OCR and parsing may be wrong; compare against the original prescription.
5. **Label evidence:** OpenFDA and DailyMed label sections are general product information. They are not patient-specific dosing instructions and may differ by strength, formulation, route, indication or revision date.
6. **Disease questions:** Report conditions already documented in the patient's records. Do not infer a diagnosis from symptoms.
7. **Medicine selection:** Do not recommend or rank a medicine for an individual patient. Present evidence for clinician interpretation.
8. **Escalation:** Potential emergency symptoms must trigger advice to seek urgent in-person/emergency care, not continued chatbot troubleshooting.
9. **Access control:** Patients may access only their own records. Doctors may access only patients assigned to them and only after approval. Administrative actions must be role-restricted and audited.
10. **Privacy:** Use synthetic data for demos. Never commit real patient information, credentials, or private uploads.

## Verification status

The project previously passed 44 Python tests and a React production build in the developer's Codespaces environment. Evidence-grounded conversational changes have since been committed and **must be re-tested in Codespaces and through GitHub Actions before submission**. A passing test suite verifies software behavior covered by those tests; it does not prove clinical correctness.

## Required evaluation before claiming clinical validation

- Build a clinician-reviewed gold-standard set of medication pairs, including positive, negative, ambiguous and out-of-coverage cases.
- Measure medicine normalization coverage and accuracy separately from interaction classification.
- Measure interaction sensitivity, precision, specificity and false-negative behavior; document dataset coverage and version.
- Test OCR and medicine extraction across clean scans, low-quality images, handwritten documents (if supported), multiple pages and varied layouts.
- Compare dosage extraction with the source prescription and independently verify product-label evidence.
- Review patient-facing responses for factual correctness, readability, uncertainty and unsafe advice.
- Conduct privacy, access-control, auditability, usability and failure-mode reviews.
- Record reviewer qualifications, protocol, dataset provenance, results, limitations and approval.

Until this work is complete, describe the system as **software-tested academic decision support**, not clinically validated or ready for unsupervised patient care.
