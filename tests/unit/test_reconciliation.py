from app.ai.assessment.reconciliation import MedicationReconciler


def test_reconciliation_separates_active_historical_and_discontinued():
    records = [{
        "document": {
            "medicines": [
                {
                    "medicine_name": "Metformin",
                    "status": "active",
                    "source_text": "Current Metformin 500 mg"
                },
                {
                    "medicine_name": "Atorvastatin",
                    "status": "historical",
                    "source_text": "Previous Atorvastatin"
                },
                {
                    "medicine_name": "Lisinopril",
                    "status": "discontinued",
                    "source_text": "Discontinued Lisinopril"
                }
            ]
        }
    }]
    result = MedicationReconciler().reconcile(
        records,
        [{"medicine_name": "Amoxicillin"}]
    )

    assert [item["medicine_name"] for item in result["active"]] == [
        "Metformin"
    ]
    assert result["historical_medicines"] == ["Atorvastatin"]
    assert result["discontinued_medicines"] == ["Lisinopril"]
    assert result["assessment_medicines"] == [
        "Metformin", "Amoxicillin"
    ]


def test_reconciliation_never_treats_missing_status_as_active():
    result = MedicationReconciler().reconcile([{
        "document": {
            "medicines": [{
                "medicine_name": "Unknown medicine",
                "source_text": "Unknown medicine 10 mg"
            }]
        }
    }])
    assert result["unverified"][0]["medicine_name"] == "Unknown medicine"
    assert result["assessment_medicines"] == ["Unknown medicine"]
