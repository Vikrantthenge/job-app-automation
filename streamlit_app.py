import os
from pathlib import Path
import pandas as pd
import streamlit as st

from jsearch_scraper import fetch_jobs_jsearch
from scoring import assess_job
from database import init_db, upsert_jobs, get_jobs, update_job_status, update_eligibility, add_note
from resume_studio import extract_resume_text, analyse_resume_jd, build_edit_plan

st.set_page_config(page_title="Job Search Command Center", page_icon="🎯", layout="wide")
init_db()
wordmark_path = Path(__file__).parent / "assets" / "command_center_wordmark.svg"
if wordmark_path.exists():
    st.image(str(wordmark_path), width=600)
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

search_tab, rec_tab, tracker_tab, profile_tab, resume_tab = st.tabs(["Search jobs", "Today's recommendations", "Saved jobs & tracker", "Profile & scoring", "Resume Studio"])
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

with resume_tab:
    st.subheader("Resume Studio")
    st.write("Compare a resume with a target job description, review evidence gaps, and approve an edit plan before making any changes.")
    st.info("Privacy and persistence: uploaded resumes are processed in this Streamlit session and are not committed to GitHub. Session uploads and the review log can disappear when the session ends or the app restarts. Download your review plan and keep your own approved resume files.")
    uploaded_files = st.file_uploader("Upload your current resume version(s)", type=["pdf", "docx"], accept_multiple_files=True, key="resume_uploads")
    if uploaded_files:
        upload_names = [f.name for f in uploaded_files]
        selected_resume_name = st.selectbox("Choose the base resume", upload_names,
            index=next((i for i, n in enumerate(upload_names) if "operations_strategy" in n.lower()), 0))
        selected_file = next(f for f in uploaded_files if f.name == selected_resume_name)
        try:
            resume_text = extract_resume_text(selected_file.name, selected_file.getvalue())
            st.caption(f"Loaded {selected_file.name} · {len(resume_text.split())} words extracted")
            if not resume_text:
                st.warning("No selectable text was extracted. This may be a scanned PDF; upload a text-based PDF or DOCX.")
        except Exception as exc:
            resume_text = ""
            st.error(f"Could not read this resume: {exc}")
    else:
        selected_resume_name = ""
        resume_text = ""
        st.caption("Suggested starting point: Vikrant_Thenge_Operations_Strategy_Resume.pdf. Keep the AOCC version for airport operations control roles.")

    saved_records = get_jobs()
    job_options = {"Paste a job description": None}
    for record in saved_records:
        job_options[f"{record.get('title', 'Untitled')} | {record.get('company', 'Unknown')} (ID {record.get('id')})"] = record
    selected_job_label = st.selectbox("Use a saved vacancy or paste a JD", list(job_options.keys()))
    selected_job = job_options[selected_job_label]
    default_title = selected_job.get("title", "") if selected_job else ""
    default_company = selected_job.get("company", "") if selected_job else ""
    default_jd = selected_job.get("description", "") if selected_job else ""
    jd_title = st.text_input("Target job title", value=default_title, key=f"jd_title_{selected_job_label}")
    jd_company = st.text_input("Employer", value=default_company, key=f"jd_company_{selected_job_label}")
    jd_text = st.text_area("Full job description", value=default_jd, height=240,
        placeholder="Paste the complete job description, including responsibilities, essential criteria, shift requirements and qualifications.", key=f"jd_text_{selected_job_label}")
    if selected_job and len(default_jd.strip()) < 300:
        st.warning("The saved vacancy description may be incomplete. Paste the full JD before relying on this comparison.")
    if st.button("Compare resume with JD", type="primary", disabled=not (resume_text.strip() and jd_text.strip()), key="run_resume_review"):
        analysis = analyse_resume_jd(resume_text, jd_text)
        st.session_state["resume_analysis"] = analysis
        st.session_state["resume_plan"] = build_edit_plan(selected_resume_name, jd_title, jd_company, analysis)
        st.session_state["resume_review_meta"] = {"resume": selected_resume_name, "title": jd_title, "company": jd_company, "job_id": selected_job.get("id") if selected_job else ""}
        st.session_state["resume_review_text"] = st.session_state["resume_plan"]
        st.session_state["resume_plan_editor"] = st.session_state["resume_plan"]
        st.session_state["resume_review_approved"] = False
        st.session_state["resume_plan_approval"] = False

    analysis = st.session_state.get("resume_analysis")
    if analysis:
        meta = st.session_state.get("resume_review_meta", {})
        score_col, gaps_col = st.columns([1, 2])
        score_col.metric("JD keyword coverage", f"{analysis['keyword_score']}/100")
        score_col.caption("Heuristic coverage only, not an ATS score or probability of interview.")
        with gaps_col:
            st.markdown("**Potential keyword gaps to inspect**")
            st.write(", ".join(analysis["missing"][:30]) if analysis["missing"] else "No gaps detected by this small keyword dictionary.")
        st.markdown("**Coverage by skill group**")
        group_rows = []
        for group, values in analysis["groups"].items():
            group_rows.append({"Skill group": group, "JD terms checked": len(values["required"]),
                "Found in resume": len(values["matched"]), "Potential gaps": ", ".join(values["missing"]) or "None detected"})
        st.dataframe(pd.DataFrame(group_rows), use_container_width=True, hide_index=True)
        if analysis["warnings"]:
            st.markdown("**Evidence and integrity checks**")
            for warning in analysis["warnings"]:
                st.warning(warning)
        st.markdown("**Edit plan (editable)**")
        review_text = st.text_area("Review and revise the proposed plan before approval",
            value=st.session_state.get("resume_review_text", st.session_state.get("resume_plan", "")),
            height=300, key="resume_plan_editor")
        approve = st.checkbox("I reviewed the plan and approve these recommendations for a separate tailored copy.",
            value=st.session_state.get("resume_review_approved", False), key="resume_plan_approval")
        st.download_button("Download resume review plan (.md)", data=review_text,
            file_name="resume_review_plan.md", mime="text/markdown")
        if st.button("Record approved review in session log", disabled=not approve, key="save_resume_review"):
            history = st.session_state.setdefault("resume_review_history", [])
            history.append({"reviewed_at": pd.Timestamp.now().isoformat(timespec="seconds"),
                "job_id": meta.get("job_id", ""), "job_title": meta.get("title", ""),
                "company": meta.get("company", ""), "base_resume": meta.get("resume", ""),
                "keyword_coverage": analysis["keyword_score"], "approved": "Yes",
                "review_plan": review_text})
            st.success("Review recorded for this session. Download the log below if you need a durable copy.")
        history = st.session_state.get("resume_review_history", [])
        if history:
            st.markdown("**Resume review history (current session)**")
            history_df = pd.DataFrame([{k: v for k, v in item.items() if k != "review_plan"} for item in history])
            st.dataframe(history_df, use_container_width=True, hide_index=True)
            st.download_button("Export review history CSV", history_df.to_csv(index=False).encode("utf-8"),
                file_name="resume_review_history.csv", mime="text/csv")
        st.caption("This first version generates a review plan, not a rewritten resume file. It does not invent experience, rewrite the original upload, submit applications, or permanently store your resume. A future stage can add approved DOCX generation and durable version storage.")

st.divider()
st.caption("Keep RAPIDAPI_KEY in Streamlit Secrets only. SQLite on Streamlit Cloud may reset after restart or redeploy; use an external database for durable history.")
