from app.doctor import ai_routes


class FakeEvidence:
    def __init__(self, source):
        self.source = source

    def search(self, medicine, limit=5):
        return [{"source": self.source, "medicine": medicine}]


def test_doctor_assessment_references_all_three_sources(monkeypatch):
    monkeypatch.setattr(
        ai_routes,
        "_reference_services",
        (
            FakeEvidence("openFDA"),
            FakeEvidence("DailyMed"),
            FakeEvidence("MedlinePlus")
        )
    )

    result = ai_routes.build_medicine_references(["Metformin"])

    assert result["Metformin"]["openfda_labels"][0]["source"] == "openFDA"
    assert result["Metformin"]["dailymed_labels"][0]["source"] == "DailyMed"
    assert result["Metformin"]["patient_education"][0]["source"] == "MedlinePlus"
