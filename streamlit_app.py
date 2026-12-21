
import os
from pathlib import Path

import streamlit as st
from jsearch_scraper import fetch_jobs_jsearch


# -------------------- CONFIG --------------------
st.set_page_config(
    page_title="Job Search Command Center | Vikrant Thenge",
    page_icon="🔍",
    layout="wide",
)

TARGET_TITLES = [
    "Operations Performance Manager",
    "Operational Excellence Manager",
    "Senior Operations Manager",
    "Domain Consultant",
    "Control Tower Manager",
    "Operations Analytics Manager",
    "Operations Analytics Lead",
    "Business Operations Manager",
    "Operations Intelligence Manager",
    "Operations Strategy Manager",
    "Network Operations Manager",
    "Supply Chain Analytics Manager",
]

TARGET_DOMAINS = [
    "aviation", "airline", "air cargo", "cargo", "logistics",
    "supply chain", "transportation", "e-commerce", "airport",
    "ground handling", "operations", "mobility",
]

LEADERSHIP_TERMS = [
    "manager", "head of", "lead", "senior", "director",
    "team management", "stakeholder", "workforce planning",
    "capacity planning", "performance management",
]

ANALYTICS_TERMS = [
    "kpi", "performance", "forecasting", "cost optimization",
    "operational excellence", "continuous improvement",
    "workforce planning", "risk management", "control tower",
    "process improvement", "capacity planning", "power bi",
]


# -------------------- SCORING --------------------
def score_job(job):
    title = (job.get("title") or "").lower()
    description = (job.get("description") or "").lower()
    company = (job.get("company") or job.get("company_name") or "").lower()
    text = f"{title} {description} {company}"

    # Title alignment: 30 points
    title_score = 0
    if any(t.lower() == title for t in TARGET_TITLES):
        title_score = 30
    elif any(term in title for term in [
        "operations manager", "performance manager",
        "excellence manager", "control tower",
        "operations analytics", "domain consultant",
        "supply chain analytics manager",
    ]):
        title_score = 24
    elif any(term in title for term in [
        "operations", "logistics", "supply chain", "workforce",
    ]):
        title_score = 14

    # Relevant industry/domain: 20 points
    domain_hits = sum(1 for term in TARGET_DOMAINS if term in text)
    domain_score = min(20, domain_hits * 5)

    # Leadership alignment: 20 points
    leadership_hits = sum(1 for term in LEADERSHIP_TERMS if term in text)
    leadership_score = min(20, leadership_hits * 4)

    # Operations/analytics relevance: 20 points
    analytics_hits = sum(1 for term in ANALYTICS_TERMS if term in text)
    analytics_score = min(20, analytics_hits * 3)

    # Salary evidence: 10 points
    # JSearch data returned by the current scraper does not yet include
    # structured salary fields, so this is neutral when salary is unknown.
    salary_score = 5

    total = min(
        100,
        title_score + domain_score + leadership_score
        + analytics_score + salary_score,
    )

    # Explain the score components rather than presenting it as an ATS score.
    if total >= 75:
        decision = "Apply"
    elif total >= 50:
        decision = "Review"
    else:
        decision = "Skip"

    return {
        "total": total,
        "title": title_score,
        "domain": domain_score,
        "leadership": leadership_score,
        "analytics": analytics_score,
        "salary": salary_score,
        "decision": decision,
        "eligibility": "Not verified",
    }


# -------------------- SIDEBAR --------------------
st.sidebar.title("Vikrant Thenge")
st.sidebar.markdown("**Job Search Command Center**")
st.sidebar.markdown("[GitHub](https://github.com/vikrantthenge)")
st.sidebar.markdown("[LinkedIn](https://www.linkedin.com/in/vthenge/)")
st.sidebar.divider()

st.sidebar.subheader("Target profile")
st.sidebar.write("Senior Operations & Performance Leadership")
st.sidebar.write("Target CTC: ₹32–36 LPA")
st.sidebar.write("Location: India")
st.sidebar.caption(
    "Scores are preliminary keyword-based estimates, not verified ATS scores."
)


# -------------------- MAIN PAGE --------------------
st.title("🔍 Job Search Command Center")
st.write(
    "Find relevant operations leadership vacancies, assess role alignment, "
    "and prioritize which jobs deserve your application time."
)

st.subheader("Search jobs")

col1, col2, col3 = st.columns([2, 1, 1])

with col1:
    keyword = st.text_input(
        "Job title or keyword",
        value="Operations Performance Manager",
    )

with col2:
    location = st.text_input("Location", value="India")

with col3:
    max_results = st.number_input(
        "Maximum results",
        min_value=1,
        max_value=100,
        value=20,
        step=5,
    )

st.caption(
    "Search one role at a time for better results. Repeat for other target titles."
)

# -------------------- RESUME DOWNLOAD --------------------
resume_path = Path("assets/Vikrant_Thenge_Resume.pdf")

with st.expander("📄 Resume"):
    if resume_path.exists():
        with open(resume_path, "rb") as file:
            st.download_button(
                label="Download resume",
                data=file.read(),
                file_name="Vikrant_Thenge_Resume.pdf",
                mime="application/pdf",
            )
    else:
        st.info("Add your PDF to assets/Vikrant_Thenge_Resume.pdf to enable download.")


# -------------------- JOB SEARCH --------------------
try:
    api_key = st.secrets["RAPIDAPI_KEY"]
except Exception:
    api_key = os.getenv("RAPIDAPI_KEY", "")

if st.button("Search and score jobs", type="primary"):
    if not keyword.strip() or not location.strip():
        st.error("Enter both a job title and location.")
    elif not api_key:
        st.error(
            "RapidAPI key not found. Configure RAPIDAPI_KEY in "
            "Streamlit Secrets or as an environment variable."
        )
    else:
        try:
            with st.spinner("Fetching and assessing vacancies..."):
                jobs = fetch_jobs_jsearch(
                    keyword.strip(),
                    location.strip(),
                    api_key,
                    max_results=int(max_results),
                )

            if not jobs:
                st.warning("No jobs returned. Try another title or location.")
            else:
                # Deduplicate by company, title, and location
                unique_jobs = []
                seen = set()

                for job in jobs:
                    key = (
                        (job.get("title") or "").strip().lower(),
                        (job.get("company") or job.get("company_name") or "")
                        .strip().lower(),
                        (job.get("location") or "").strip().lower(),
                    )
                    if key not in seen:
                        seen.add(key)
                        unique_jobs.append(job)

                results = []
                for job in unique_jobs:
                    results.append((job, score_job(job)))

                results.sort(key=lambda item: item[1]["total"], reverse=True)

                st.success(f"Assessed {len(results)} unique listings.")

                apply_count = sum(
                    1 for _, score in results if score["decision"] == "Apply"
                )
                review_count = sum(
                    1 for _, score in results if score["decision"] == "Review"
                )
                skip_count = sum(
                    1 for _, score in results if score["decision"] == "Skip"
                )

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Jobs found", len(results))
                m2.metric("Apply shortlist", apply_count)
                m3.metric("Review", review_count)
                m4.metric("Skip", skip_count)

                st.divider()

                for job, score in results:
                    title = job.get("title") or "Untitled role"
                    company = (
                        job.get("company")
                        or job.get("company_name")
                        or "Unknown"
                    )
                    job_location = job.get("location") or "Location not specified"
                    link = (
                        job.get("link")
                        or job.get("job_apply_link")
                        or job.get("job_google_link")
                        or ""
                    )

                    with st.container(border=True):
                        left, right = st.columns([4, 1])

                        with left:
                            st.subheader(title)
                            st.write(f"**Company:** {company}")
                            st.write(f"**Location:** {job_location}")

                        with right:
                            st.metric("Suitability", f'{score["total"]}/100')
                            st.write(f'**Decision:** {score["decision"]}')

                        st.progress(score["total"] / 100)

                        with st.expander("Score breakdown and eligibility"):
                            st.write(f'Title alignment: {score["title"]}/30')
                            st.write(f'Domain relevance: {score["domain"]}/20')
                            st.write(
                                f'Leadership alignment: {score["leadership"]}/20'
                            )
                            st.write(
                                f'Operations/analytics relevance: '
                                f'{score["analytics"]}/20'
                            )
                            st.write(f'Salary evidence: {score["salary"]}/10')
                            st.warning(
                                "Mandatory eligibility: Not verified. "
                                "Check the full job description for required "
                                "experience, qualifications, shift conditions, "
                                "location, and other mandatory criteria."
                            )
                            st.caption(
                                "Salary fit is unverified because this version "
                                "does not yet extract and validate salary ranges."
                            )

                        if link.startswith(("https://", "http://")):
                            st.markdown(f"[Open job listing and application]({link})")
                        else:
                            st.caption("No application URL was provided.")

        except Exception as exc:
            st.error(f"Job search failed: {exc}")
            st.info(
                "Check your API key, RapidAPI quota, network connection, "
                "and jsearch_scraper.py."
            )

st.divider()
st.caption("Job Search Command Center | Built with Streamlit")
