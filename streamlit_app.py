import os
import pandas as pd
import streamlit as st

from jsearch_scraper import fetch_jobs_jsearch
from scoring import assess_job
from database import init_db, upsert_jobs, get_jobs, update_job_status, update_eligibility, add_note

st.set_page_config(page_title="Job Search Command Center", page_icon="🎯", layout="wide")
init_db()
st.title("🎯 Job Search Command Center")
st.caption("Senior operations and analytics leadership | India | Target CTC ₹32–36 LPA")

with st.sidebar:
    st.header("Candidate targets")
    st.write("Operations Performance Manager")
    st.write("Operational Excellence Manager")
    st.write("Senior Operations Manager")
    st.write("Domain Consultant")
    st.write("Control Tower Manager")
    st.write("Operations Analytics Manager / Lead")
    st.write("**Target CTC:** ₹32–36 LPA")
    st.caption("Transparent heuristic, not an ATS score.")

try:
    api_key = st.secrets.get("RAPIDAPI_KEY", "")
except Exception:
    api_key = ""
api_key = api_key or os.getenv("RAPIDAPI_KEY", "")

search_tab, tracker_tab = st.tabs(["Search & assess", "Saved jobs & tracker"])
with search_tab:
    st.subheader("Find vacancies")
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        keyword = st.text_input("Job title / keyword", "Operations Performance Manager")
    with c2:
        location = st.text_input("Location", "India")
    with c3:
        limit = st.number_input("Maximum results", min_value=1, max_value=100, value=20, step=5)

    if st.button("Search, score and save", type="primary"):
        if not keyword.strip() or not location.strip():
            st.error("Enter both a role keyword and location.")
        elif not api_key:
            st.error("Set RAPIDAPI_KEY in Streamlit Secrets or an environment variable.")
        else:
            try:
                with st.spinner("Fetching and assessing jobs..."):
                    jobs = fetch_jobs_jsearch(keyword.strip(), location.strip(), api_key, int(limit))
                    for job in jobs:
                        job.update(assess_job(job))
                    added = upsert_jobs(jobs, source="JSearch")
                st.success(f"Processed {len(jobs)} listings. {added} new jobs saved; repeat listings updated.")
            except Exception as exc:
                st.error(f"Search failed: {exc}")

    st.markdown("**Decision rules:** suitability ≥50 is Review; below 50 is Skip. Even high scores remain Review until eligibility is verified. The score does not automatically submit applications.")
    st.info("Salary is shown as Undisclosed unless a salary expressed in LPA/lakh units is detected. Verify detected salary with the employer.")

with tracker_tab:
    st.subheader("Persistent tracker")
    records = get_jobs()
    if not records:
        st.info("No saved jobs yet. Search from the first tab.")
    else:
        df = pd.DataFrame(records)
        a, b, c = st.columns(3)
        with a:
            decision_filter = st.selectbox("Decision", ["All", "Apply", "Review", "Skip"])
        with b:
            status_filter = st.selectbox("Application status", ["All", "Saved", "To Review", "Applied", "Interview", "Rejected", "Offer", "Withdrawn"])
        with c:
            search = st.text_input("Search title or company")
        view = df.copy()
        if decision_filter != "All":
            view = view[view["decision"] == decision_filter]
        if status_filter != "All":
            view = view[view["status"] == status_filter]
        if search.strip():
            needle = search.strip().lower()
            view = view[view["title"].str.lower().str.contains(needle, regex=False) | view["company"].str.lower().str.contains(needle, regex=False)]
        st.write(f"{len(view)} of {len(df)} jobs")
        columns = ["title","company","location","suitability_score","keyword_score","eligibility","salary_fit","decision","status","last_seen"]
        st.dataframe(view[columns], use_container_width=True, hide_index=True)
        st.download_button("Export visible jobs CSV", view.to_csv(index=False).encode("utf-8"), "saved_jobs.csv", "text/csv")
        choices = {f'{r["id"]} | {r["title"]} | {r["company"]}': int(r["id"]) for _, r in view.iterrows()}
        if choices:
            label = st.selectbox("Select a job to update", list(choices))
            selected = next(r for r in records if int(r["id"]) == choices[label])
            if selected["url"]:
                st.markdown(f'[{selected["title"]}]({selected["url"]})')
            st.write(f'{selected["company"]} | {selected["location"]}')
            st.write(f'Suitability {selected["suitability_score"]}/100 | Keyword score {selected["keyword_score"]}/100')
            st.write(f'Eligibility: {selected["eligibility"]} | Salary fit: {selected["salary_fit"]}')
            st.caption(selected["assessment_reasons"] or "")
            statuses = ["Saved", "To Review", "Applied", "Interview", "Rejected", "Offer", "Withdrawn"]
            with st.form("update_tracker"):
                new_status = st.selectbox("Application status", statuses, index=statuses.index(selected["status"]))
                eligibility_options = ["Unknown", "Pass", "Fail"]
                current_eligibility = selected["eligibility"] if selected["eligibility"] in eligibility_options else "Unknown"
                new_eligibility = st.selectbox("Mandatory eligibility (verify against the full JD)", eligibility_options, index=eligibility_options.index(current_eligibility), help="Pass means you personally verified all mandatory criteria. Fail means at least one mandatory requirement is not met.")
                note = st.text_area("Add note or follow-up details")
                submitted = st.form_submit_button("Save tracker update")
                if submitted:
                    update_job_status(selected["id"], new_status)
                    update_eligibility(selected["id"], new_eligibility)
                    if note.strip():
                        add_note(selected["id"], note.strip())
                    st.success("Update saved. Refresh the page to see the latest data.")

st.divider()
st.caption("On Streamlit Cloud, local SQLite storage may reset on redeploy or container restart. Never commit secrets.toml or the database file.")
