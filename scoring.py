import re

TARGET_TITLES = [
    "operations performance manager", "operational excellence manager",
    "senior operations manager", "domain consultant", "control tower manager",
    "operations analytics manager", "operations analytics lead",
    "business operations manager", "operations intelligence manager",
    "operations strategy manager", "network operations manager",
    "supply chain analytics manager", "operations manager",
]
DOMAIN = ["aviation", "airline", "air cargo", "cargo", "logistics", "supply chain",
          "transportation", "airport", "ground handling", "e-commerce", "mobility"]
LEADERSHIP = ["team management", "people management", "stakeholder management",
              "workforce planning", "capacity planning", "operations manager",
              "senior manager", "leadership", "team lead", "manager", "budget ownership"]
OPS_ANALYTICS = ["kpi", "performance management", "forecasting", "cost optimization",
                 "operational excellence", "continuous improvement", "workforce planning",
                 "risk management", "control tower", "process improvement",
                 "capacity planning", "power bi", "sql", "analytics", "service levels"]
SALARY_RE = re.compile(r"(?:₹|rs\.?|inr)?\s*([0-9]+(?:\.[0-9]+)?)\s*(lpa|lakhs?|lacs?)", re.I)
TARGET_MIN_LPA = 32
TARGET_MAX_LPA = 36

def _hits(text, terms):
    return [term for term in terms if term in text]

def assess_job(job, profile=None):
    """Explainable heuristic rubric: title 25, domain 20, seniority 15,
    transferable evidence 15, salary 10, location/work mode 10, technical 5.
    Eligibility remains a separate manual gate.
    """
    profile = profile or {}
    title = (job.get("title") or "").strip()
    description = (job.get("description") or "").strip()
    text = f"{title} {description}".lower()
    title_lower = title.lower()

    exact_title = any(title_lower == term for term in TARGET_TITLES)
    title_hits = [term for term in TARGET_TITLES if term in title_lower]
    if exact_title:
        title_score = 25
    elif title_hits:
        title_score = 21
    elif any(term in title_lower for term in ["operations", "logistics", "supply chain", "workforce", "control tower", "station manager"]):
        title_score = 14
    else:
        title_score = 4 if any(term in title_lower for term in ["manager", "lead", "head", "consultant"]) else 0

    domain_hits = _hits(text, DOMAIN)
    domain_score = min(20, round(len(domain_hits) / max(1, len(DOMAIN)) * 20))
    # Give a minimum domain score when a target domain is explicitly present.
    if domain_hits:
        domain_score = max(8, min(20, len(domain_hits) * 4))

    seniority_terms = ["manager", "lead", "head", "director", "senior", "team management",
                       "people management", "stakeholder management", "workforce planning",
                       "budget", "team"]
    seniority_hits = _hits(text, seniority_terms)
    seniority_score = min(15, len(seniority_hits) * 2)

    evidence_terms = ["kpi", "performance", "forecasting", "cost", "risk", "process improvement",
                      "service level", "capacity", "workforce", "vendor", "audit", "optimization",
                      "operational excellence", "continuous improvement"]
    evidence_hits = _hits(text, evidence_terms)
    evidence_score = min(15, len(evidence_hits) * 2)

    salary_values = [float(m.group(1)) for m in SALARY_RE.finditer(text)
                     if 1 <= float(m.group(1)) <= 500]
    low, high = (min(salary_values), max(salary_values)) if salary_values else (None, None)
    if low is None:
        salary_score, salary_fit = 5, "Undisclosed"
        salary_reason = "Salary not detected in supported LPA/lakh format; confirm with employer."
    elif high < TARGET_MIN_LPA:
        salary_score, salary_fit = 0, "Below target"
        salary_reason = f"Detected ₹{low:g}–₹{high:g} LPA; below ₹{TARGET_MIN_LPA}–{TARGET_MAX_LPA} LPA target. Verify source."
    elif low > TARGET_MAX_LPA:
        salary_score, salary_fit = 8, "Above target"
        salary_reason = f"Detected ₹{low:g}–₹{high:g} LPA; confirm role scope and actual offered range."
    else:
        salary_score, salary_fit = 10, "Potential fit"
        salary_reason = f"Detected ₹{low:g}–₹{high:g} LPA; verify with employer."

    location = (job.get("location") or "").lower()
    preferred_locations = [x.lower() for x in profile.get("preferred_locations", ["mumbai", "pune", "bengaluru", "india", "remote", "hybrid"])]
    location_score = 10 if any(x in location for x in preferred_locations) else (5 if not location or location == "unspecified" else 2)

    technical_terms = ["power bi", "tableau", "sql", "python", "excel", "analytics", "dashboard", "forecasting"]
    technical_hits = _hits(text, technical_terms)
    technical_score = min(5, len(technical_hits))

    suitability = min(100, title_score + domain_score + seniority_score + evidence_score + salary_score + location_score + technical_score)
    all_terms = list(dict.fromkeys(TARGET_TITLES + DOMAIN + LEADERSHIP + OPS_ANALYTICS))
    keyword_score = round(100 * len(_hits(text, all_terms)) / max(1, len(all_terms)))

    eligibility_reason = ("Full job description unavailable." if not description else
        "Manual verification required: essential experience, qualifications, people leadership, location and shift requirements.")
    if not description:
        eligibility_reason += " Score confidence is low because the description is missing."

    decision = "Review" if suitability >= 55 else "Skip"
    if suitability >= 75:
        decision = "Review"  # Apply is only possible after eligibility is manually passed.
    reasons = [
        f"Role alignment {title_score}/25",
        f"Domain fit {domain_score}/20 ({', '.join(domain_hits) if domain_hits else 'limited target-domain evidence'})",
        f"Seniority/leadership {seniority_score}/15",
        f"Transferable outcomes {evidence_score}/15",
        f"Salary fit {salary_score}/10",
        f"Location/work mode {location_score}/10",
        f"Technical relevance {technical_score}/5",
        eligibility_reason, salary_reason,
    ]
    return {
        "suitability_score": suitability, "keyword_score": keyword_score,
        "title_score": title_score, "domain_score": domain_score,
        "leadership_score": seniority_score, "operations_analytics_score": evidence_score,
        "evidence_score": technical_score, "eligibility": "Unknown",
        "salary_fit": salary_fit, "decision": decision,
        "assessment_reasons": " | ".join(reasons),
    }
