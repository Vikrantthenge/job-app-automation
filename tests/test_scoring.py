from scoring import assess_job


def test_score_fields_and_unknown_salary():
    result = assess_job({
        "title": "Operations Performance Manager",
        "description": (
            "Aviation operations leader responsible for KPI performance, workforce planning, "
            "capacity planning, stakeholder management, cost optimization and continuous "
            "improvement. " * 8
        ),
    })
    assert 0 <= result["suitability_score"] <= 100
    assert 0 <= result["keyword_score"] <= 100
    assert result["eligibility"] == "Unknown"
    assert result["salary_fit"] == "Undisclosed"
