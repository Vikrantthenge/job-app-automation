from resume_studio import analyse_resume_jd, build_edit_plan


def test_keyword_coverage_only_uses_terms_in_job_description():
    result = analyse_resume_jd(
        "Operations leader with workforce planning, KPI dashboards, aviation and Power BI experience.",
        "The role requires workforce planning, KPI reporting, aviation operations and Power BI."
    )
    assert result["keyword_score"] == 100
    assert result["missing"] == []


def test_missing_keywords_are_reported_without_being_auto_added():
    result = analyse_resume_jd(
        "Operations manager with aviation and vendor management experience.",
        "Role requires aviation, workforce planning, capacity planning and SQL."
    )
    assert "aviation" in result["matched"]
    assert "workforce planning" in result["missing"]
    assert "sql" in result["missing"]


def test_edit_plan_includes_integrity_checks_and_limitations():
    analysis = analyse_resume_jd(
        "Built a self-directed portfolio using simulated data and improved results by 20%.",
        "Operations manager role requiring KPI reporting."
    )
    plan = build_edit_plan("master.pdf", "Operations Manager", "Example Co", analysis)
    assert "Example Co" in plan
    assert "not a validated ATS score" in plan
    assert "simulated/synthetic results" in plan
