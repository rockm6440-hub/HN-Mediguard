from collections import Counter
import networkx as nx


class MedicationDashboard:

    def generate(self, assessment):

        interactions = assessment.get(
            "interaction_assessment", {}
        ).get("interactions", [])

        graph = nx.Graph()
        severity = Counter()

        for medicine in assessment.get("medications", []):
            graph.add_node(str(medicine))

        for item in interactions:
            a = item.get("medicine_a")
            b = item.get("medicine_b")

            if not a or not b:
                continue

            graph.add_node(a)
            graph.add_node(b)

            graph.add_edge(
                a,
                b,
                severity=item.get("severity", "Unknown"),
                status=item.get("status", "unknown")
            )

            severity[item.get("severity", "Unknown")] += 1

        return {
            "interaction_network": {
                "nodes": [
                    {"id": node} for node in graph.nodes
                ],
                "edges": [
                    {
                        "source": a,
                        "target": b,
                        **data
                    }
                    for a, b, data in graph.edges(data=True)
                ]
            },
            "severity_distribution": dict(severity),
            "medication_summary": {
                "total_medications": len(
                    assessment.get("medications", [])
                ),
                "total_interactions": len(interactions),
                "total_findings": assessment.get(
                    "finding_count", 0
                ),
                "clinical_review_required": assessment.get(
                    "clinical_review_required", True
                )
            }
        }
