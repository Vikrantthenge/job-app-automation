import os
from pathlib import Path
import pandas as pd
import streamlit as st

from jsearch_scraper import fetch_jobs_jsearch
from scoring import assess_job
from database import init_db, upsert_jobs, get_jobs, update_job_status, update_eligibility, add_note

st.set_page_config(page_title="Job Search Command Center", page_icon="🎯", layout="wide")
init_db()
logo_path = Path(__file__).parent / "assets" / "command_center_logo.svg"
with st.sidebar:
    if logo_path.exists():
        st.image(str(logo_path), width=100)
st.title("Job Search Command Center")
st.caption("Your personal career and job-match engine | Operations • Analytics • Leadership")

with st.sidebar:
    st.header("Your career profile")
    st.caption("Adjust these settings to personalise job-fit scoring.")
    target_min = st.number_input("Minimum target CTC (₹ LPA)", min_value=1, max_value=200, value=32)
    target_max = st.number_input("Preferred target CTC (₹ LPA)", min_value=int(target_min), max_value=250, value=max(36, int(target_min)))
    preferred_locations = st.multiselect("Preferred locations / work modes",
        ["Mumbai", "Pune", "Bengaluru", "India", "Remote", "Hybrid", "UAE", "Qatar", "Singapore"],
        default=["Mumbai", "Pune", "Bengaluru", "India", "Remote", "Hybrid"])
    target_roles = st.multiselect("Priority roles",
        ["Operations Performance Manager", "Operational Excellence Manager", "Senior Operations Manager",
         "Domain Consultant", "Control Tower Manager", "Operations Analytics Manager",
         "Operations Analytics Lead", "Business Operations Manager", "Network Operations Manager",
         "Supply Chain Analytics Manager"],
        default=["Operations Performance Manager", "Operational Excellence Manager", "Senior Operations Manager",
                 "Domain Consultant", "Control Tower Manager", "Operations Analytics Manager"])
    st.caption("Airline operations and station-management experience is treated as domain experience. Portfolio projects support your transition story but are not counted as paid analytics-management tenure.")

profile = {"target_min_lpa": int(target_min), "target_max_lpa": int(target_max),
           "preferred_locations": preferred_locations, "target_roles": target_roles}
try:
    api_key = st.secrets.get("RAPIDAPI_KEY", "")
except Exception:
    api_key = ""
api_key = api_key or os.getenv("RAPIDAPI_KEY", "")

search_tab, rec_tab, tracker_tab, profile_tab = st.tabs(["Search jobs", "Today's recommendations", "Saved jobs & tracker", "Profile & scoring"])
with search_tab:
    st.subheader("Find vacancies")
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        keyword = st.text_input("Job title / keyword", "Operations Performance Manager")
    with c2:
        location = st.text_input("Location", "India")
    with c3:
        limit = st.number_input("Maximum results", min_value=1, max_value=100, value=20, step=5)
    if st.button("Search, score and save", type="primary", use_container_width=True):
        if not keyword.strip() or not location.strip():
            st.error("Enter both a role keyword and location.")
        elif not api_key:
            st.error("Set RAPIDAPI_KEY in Streamlit Community Cloud → App settings → Secrets.")
        else:
            try:
                with st.spinner("Fetching and assessing vacancies..."):
                    jobs = fetch_jobs_jsearch(keyword.strip(), location.strip(), api_key, int(limit))
                    for job in jobs:
                        job.update(assess_job(job, profile))
                    added = upsert_jobs(jobs, source="JSearch")
                st.success(f"Processed {len(jobs)} listings. {added} new jobs saved; repeat listings updated.")
                st.rerun()
            except Exception as exc:
                st.error(f"Search failed: {exc}")
    st.markdown("**Decision bands**")
    a,b,c = st.columns(3)
    a.metric("Apply", "75–100", help="Only after eligibility is manually verified as Pass and no known salary disqualifier exists.")
    b.metric("Review", "55–74", help="Potentially relevant; check unresolved requirements.")
    c.metric("Skip", "0–54", help="Lower-priority match, or a confirmed mandatory disqualifier.")
    st.info("The score is an explainable heuristic, not a validated ATS score or hiring prediction. Salary detection supports common LPA/lakh expressions only. No application is submitted automatically.")

with rec_tab:
    st.subheader("Your shortlist")
    records = get_jobs()
    if not records:
        st.info("No saved jobs yet. Search vacancies in the first tab.")
    else:
        df = pd.DataFrame(records)
        df["suitability_score"] = pd.to_numeric(df["suitability_score"], errors="coerce").fillna(0).astype(int)
        priority = df[df["decision"].isin(["Apply", "Review"])].sort_values(["suitability_score","last_seen"], ascending=[False,False])
        if priority.empty:
            st.info("No current Apply/Review recommendations. Search more broadly or adjust your profile.")
        else:
            st.write(f"Showing up to 30 priority jobs from {len(df)} saved listings.")
            for _, row in priority.head(30).iterrows():
                with st.container(border=True):
                    left, right = st.columns([5,1])
                    with left:
                        st.markdown(f"**{row['title']}**")
                        st.caption(f"{row['company']} • {row['location']}")
                        st.write((row.get("assessment_reasons") or "No reasons available.").replace(" | ", "  \n"))
                        if row.get("url"):
                            st.markdown(f"[Open vacancy and verify full job description]({row['url']})")
                    with right:
                        st.metric("Match", f"{int(row['suitability_score'])}/100")
                        st.warning("REVIEW" if row.get("decision") != "Apply" else "APPLY")
                        st.caption(f"Eligibility: {row.get('eligibility','Unknown')}")
                    if row.get("eligibility") == "Unknown":
                        st.caption("Next step: verify mandatory qualifications, experience, shift and location requirements.")

with tracker_tab:
    st.subheader("Saved jobs and application tracker")
    records = get_jobs()
    if not records:
        st.info("No saved jobs yet. Search from the first tab.")
    else:
        df = pd.DataFrame(records)
        a,b,c,d = st.columns(4)
        decision_filter = a.selectbox("Recommendation", ["All","Apply","Review","Skip"])
        status_filter = b.selectbox("Application status", ["All","Saved","To Review","Applied","Interview","Rejected","Offer","Withdrawn"])
        eligibility_filter = c.selectbox("Eligibility", ["All","Unknown","Pass","Fail"])
        search = d.text_input("Title or company")
        view = df.copy()
        if decision_filter != "All": view = view[view["decision"] == decision_filter]
        if status_filter != "All": view = view[view["status"] == status_filter]
        if eligibility_filter != "All": view = view[view["eligibility"] == eligibility_filter]
        if search.strip():
            needle = search.strip().lower()
            view = view[view["title"].fillna("").str.lower().str.contains(needle, regex=False) | view["company"].fillna("").str.lower().str.contains(needle, regex=False)]
        st.write(f"{len(view)} of {len(df)} jobs")
        columns = ["title","company","location","suitability_score","keyword_score","eligibility","salary_fit","decision","status","last_seen"]
        st.dataframe(view[[x for x in columns if x in view.columns]], use_container_width=True, hide_index=True)
        st.download_button("Export visible jobs CSV", view.to_csv(index=False).encode("utf-8"), "saved_jobs.csv", "text/csv")
        choices = {f'{r["id"]} | {r["title"]} | {r["company"]}': int(r["id"]) for _,r in view.iterrows()}
        if choices:
            label = st.selectbox("Select a job to update", list(choices))
            selected = next(r for r in records if int(r["id"]) == choices[label])
            if selected.get("url"): st.markdown(f'[{selected["title"]}]({selected["url"]})')
            st.write(f'{selected["company"]} • {selected["location"]}')
            st.write(f'Suitability {selected["suitability_score"]}/100 | Keyword score {selected["keyword_score"]}/100')
            st.caption(selected.get("assessment_reasons") or "")
            statuses = ["Saved","To Review","Applied","Interview","Rejected","Offer","Withdrawn"]
            eligibilities = ["Unknown","Pass","Fail"]
            with st.form("update_tracker"):
                new_status = st.selectbox("Application status", statuses, index=statuses.index(selected["status"]) if selected["status"] in statuses else 0)
                current = selected["eligibility"] if selected["eligibility"] in eligibilities else "Unknown"
                new_eligibility = st.selectbox("Mandatory eligibility", eligibilities, index=eligibilities.index(current),
                    help="Pass means you checked the full JD and meet every mandatory criterion.")
                note = st.text_area("Notes / follow-up details")
                if st.form_submit_button("Save tracker update"):
                    update_job_status(selected["id"], new_status)
                    update_eligibility(selected["id"], new_eligibility)
                    if note.strip(): add_note(selected["id"], note.strip())
                    st.success("Tracker updated.")
                    st.rerun()

with profile_tab:
    st.subheader("Your profile and scoring transparency")
    st.markdown("**Target roles**")
    for role in target_roles: st.write(f"• {role}")
    st.markdown(f"**Target CTC:** ₹{target_min}–₹{target_max} LPA")
    st.markdown(f"**Preferred locations / work modes:** {', '.join(preferred_locations) if preferred_locations else 'No preferences selected'}")
    st.markdown("**Relevant evidence**")
    st.write("- Airline operations, station management, flight operations and operational control.")
    st.write("- KPI governance, workforce/capacity planning, operational risk and cost optimisation.")
    st.write("- Analytics portfolio projects support your career-transition story; they are not counted as paid analytics-management tenure.")
    st.markdown("**Scoring rubric**")
    st.table(pd.DataFrame([
        {"Factor":"Role alignment","Weight":"25"},
        {"Factor":"Domain fit","Weight":"20"},
        {"Factor":"Seniority / leadership evidence","Weight":"15"},
        {"Factor":"Transferable outcomes","Weight":"15"},
        {"Factor":"Salary fit","Weight":"10"},
        {"Factor":"Location / work mode","Weight":"10"},
        {"Factor":"Technical relevance","Weight":"5"},
    ]))
    st.warning("Rule-based score, not a hiring prediction. It cannot verify employer claims or prove eligibility. Always read the full vacancy. Profile settings are session-based in this version.")

st.divider()
st.caption("Keep RAPIDAPI_KEY in Streamlit Secrets only. SQLite on Streamlit Cloud may reset after restart or redeploy; use an external database for durable history.")
