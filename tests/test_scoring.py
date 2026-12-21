from scoring import assess_job
from database import _decision


def test_score_fields_and_unknown_salary():
    result = assess_job({
        "title": "Operations Performance Manager",
        "location": "Mumbai, India",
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
    assert result["decision"] in ("Review", "Skip")


def test_profile_changes_target_salary_and_locations():
    result = assess_job(
        {"title": "Operations Performance Manager",
         "location": "Pune, India",
         "description": "Operations manager in logistics with KPI and workforce planning. Salary 28 LPA."},
        {"target_min_lpa": 32, "target_max_lpa": 36,
         "preferred_locations": ["Pune"], "target_roles": ["Operations Performance Manager"]},
    )
    assert result["salary_fit"] == "Below target"


def test_apply_requires_verified_eligibility_and_score():
    assert _decision(80, "Potential fit", "Unknown") == "Review"
    assert _decision(80, "Potential fit", "Pass") == "Apply"
    assert _decision(80, "Potential fit", "Fail") == "Skip"
    assert _decision(60, "Potential fit", "Pass") == "Review"
    assert _decision(90, "Below target", "Pass") == "Review"
