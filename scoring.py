import re

TARGET_TITLES = [
    "operations performance manager", "operational excellence manager",
    "senior operations manager", "domain consultant", "control tower manager",
    "operations analytics manager", "operations analytics lead",
    "business operations manager", "operations intelligence manager",
    "operations strategy manager", "network operations manager",
    "supply chain analytics manager",
]
DOMAIN = ["aviation", "airline", "air cargo", "cargo", "logistics", "supply chain",
          "transportation", "airport", "ground handling", "e-commerce", "mobility"]
LEADERSHIP = ["team management", "people management", "stakeholder management",
              "workforce planning", "capacity planning", "operations manager",
              "senior manager", "leadership", "team lead", "manager"]
OPS_ANALYTICS = ["kpi", "performance management", "forecasting", "cost optimization",
                 "operational excellence", "continuous improvement", "workforce planning",
                 "risk management", "control tower", "process improvement",
                 "capacity planning", "power bi", "sql", "analytics"]
SALARY_RE = re.compile(r"(?:₹|rs\.?|inr)?\s*([0-9]+(?:\.[0-9]+)?)\s*(lpa|lakhs?|lacs?)", re.I)

def _hits(text, terms):
    return [term for term in terms if term in text]

def assess_job(job):
    title = (job.get("title") or "").strip()
    description = (job.get("description") or "").strip()
    text = f"{title} {description}".lower()
    title_lower = title.lower()

    if title_lower in TARGET_TITLES:
        title_score = 30
    elif any(term in title_lower for term in TARGET_TITLES):
        title_score = 24
    elif any(term in title_lower for term in ["operations", "logistics", "supply chain", "workforce", "control tower"]):
        title_score = 14
    else:
        title_score = 0

    domain_hits = _hits(text, DOMAIN)
    leadership_hits = _hits(text, LEADERSHIP)
    analytics_hits = _hits(text, OPS_ANALYTICS)
    domain_score = min(20, len(domain_hits) * 5)
    leadership_score = min(20, len(leadership_hits) * 4)
    analytics_score = min(20, len(analytics_hits) * 3)

    salary_values = [float(m.group(1)) for m in SALARY_RE.finditer(text)
                     if 1 <= float(m.group(1)) <= 500]
    low, high = (min(salary_values), max(salary_values)) if salary_values else (None, None)
    evidence_score = (5 if len(description) >= 800 else 3 if len(description) >= 300 else 0)
    if low is not None:
        evidence_score += 5
    suitability = min(100, title_score + domain_score + leadership_score + analytics_score + evidence_score)
    all_terms = list(dict.fromkeys(TARGET_TITLES + DOMAIN + LEADERSHIP + OPS_ANALYTICS))
    keyword_score = round(100 * len(_hits(text, all_terms)) / max(1, len(all_terms)))

    eligibility_reason = ("Full job description unavailable." if not description else
        "Manual check required for experience, qualifications, location, shifts and mandatory criteria.")
    if low is None:
        salary_fit, salary_reason = "Undisclosed", "No salary range in LPA/lakh units detected."
    elif high < 32:
        salary_fit, salary_reason = "Below target", f"Detected ₹{low:g}–₹{high:g} LPA; below ₹32–36 LPA target. Verify source."
    elif low > 36:
        salary_fit, salary_reason = "Above target", f"Detected ₹{low:g}–₹{high:g} LPA; confirm employer range."
    else:
        salary_fit, salary_reason = "Potential fit", f"Detected ₹{low:g}–₹{high:g} LPA; verify with employer."

    decision = "Review" if suitability >= 50 else "Skip"
    reasons = [
        f"Title alignment {title_score}/30",
        f"Domain {domain_score}/20 ({', '.join(domain_hits) if domain_hits else 'no target terms detected'})",
        f"Leadership {leadership_score}/20",
        f"Operations/analytics {analytics_score}/20",
        f"Evidence quality {evidence_score}/10",
        eligibility_reason, salary_reason,
    ]
    return {
        "suitability_score": suitability, "keyword_score": keyword_score,
        "title_score": title_score, "domain_score": domain_score,
        "leadership_score": leadership_score, "operations_analytics_score": analytics_score,
        "evidence_score": evidence_score, "eligibility": "Unknown",
        "salary_fit": salary_fit, "decision": decision,
        "assessment_reasons": " | ".join(reasons),
    }
