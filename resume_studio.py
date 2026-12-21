"""Resume Studio utilities for local, user-controlled resume/JD review."""
import io
import re
from pathlib import Path

KEYWORD_GROUPS = {
    "Operations leadership": ["operations management", "operational excellence", "stakeholder management", "people management", "team leadership", "vendor management", "budget", "sop"],
    "Performance & improvement": ["kpi", "sla", "performance management", "root cause analysis", "continuous improvement", "process improvement", "service delivery", "cost optimization"],
    "Workforce & capacity": ["workforce planning", "capacity planning", "staffing", "rostering", "resource allocation", "manpower", "shift planning"],
    "Domain": ["aviation", "airline", "airport", "air cargo", "logistics", "supply chain", "control tower", "ground handling", "transportation"],
    "Analytics & reporting": ["power bi", "tableau", "advanced excel", "sql", "python", "dashboard", "forecasting", "data quality", "mis reporting"],
}

def extract_resume_text(file_name, file_bytes):
    suffix = Path(file_name).suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if suffix == ".docx":
        from docx import Document
        doc = Document(io.BytesIO(file_bytes))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n".join(parts).strip()
    raise ValueError("Upload a PDF or DOCX resume.")

def analyse_resume_jd(resume_text, jd_text):
    resume_lower = re.sub(r"\s+", " ", resume_text.lower())
    jd_lower = re.sub(r"\s+", " ", jd_text.lower())
    groups = {}
    all_terms = []
    matched_terms = []
    missing_terms = []
    for group, terms in KEYWORD_GROUPS.items():
        required = [term for term in terms if term in jd_lower]
        if not required:
            required = terms
        matched = [term for term in required if term in resume_lower]
        missing = [term for term in required if term not in resume_lower]
        groups[group] = {"required": required, "matched": matched, "missing": missing}
        all_terms.extend(required)
        matched_terms.extend(matched)
        missing_terms.extend(missing)
    keyword_score = round(100 * len(matched_terms) / max(1, len(all_terms)))
    metrics = re.findall(r"(?:₹\s*)?\b\d+(?:\.\d+)?\s*(?:%|lpa|lakhs?|lacs?|crore|cr)\b", resume_lower)
    warnings = []
    if metrics:
        warnings.append("Verify each quantified achievement and confirm the number, period, context and personal contribution before submission: " + ", ".join(dict.fromkeys(metrics[:12])))
    if any(term in resume_lower for term in ["simulated", "synthetic data", "self-directed", "portfolio"]):
        warnings.append("Keep self-directed portfolio work clearly separate from paid employment, and label simulated/synthetic results.")
    if "data engineer" in resume_lower and "data engineer" not in jd_lower:
        warnings.append("Check whether the Data Engineer contract entry belongs in this tailored version and whether its dates and scope are accurate.")
    if not any(term in resume_lower for term in ["linkedin", "github", "portfolio"]):
        warnings.append("Check that the contact header includes current LinkedIn and portfolio links if relevant.")
    return {"keyword_score": keyword_score, "groups": groups, "matched": list(dict.fromkeys(matched_terms)),
            "missing": list(dict.fromkeys(missing_terms)), "warnings": warnings}

def build_edit_plan(base_resume, job_title, company, analysis):
    lines = [
        "# Resume Review & Tailoring Plan",
        "",
        f"- Base resume selected: {base_resume}",
        f"- Target role: {job_title or 'Not specified'}",
        f"- Employer: {company or 'Not specified'}",
        f"- JD keyword coverage (heuristic): {analysis['keyword_score']}/100",
        "",
        "## Recommended edits",
        "1. Keep the factual master resume unchanged. Create a separate tailored copy only after reviewing these suggestions.",
        "2. Reorder the summary and first achievement bullets to mirror the job's stated priorities, using only evidence already supported by the candidate.",
        "3. Add relevant missing keywords only where the candidate has genuine experience or demonstrated project-level capability.",
    ]
    if analysis["missing"]:
        lines.append("4. Review these potential keyword gaps: " + ", ".join(analysis["missing"]) + ". Do not insert a keyword merely to increase the score.")
    else:
        lines.append("4. No gaps were detected in the current keyword dictionary; this does not prove the resume meets all requirements.")
    lines.extend(["", "## Evidence and integrity checks"])
    lines.extend([f"- {item}" for item in analysis["warnings"]] or ["- No automatic warnings were triggered. Manually verify dates, scope and all claims."])
    lines.extend(["", "## Limitations", "This is a rule-based keyword review, not an ATS score, eligibility determination or hiring prediction. The JD may be incomplete, and synonyms may be missed."])
    return "\n".join(lines) + "\n"
