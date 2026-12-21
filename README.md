# Job Search Command Center

Streamlit job-search and decision-support app for senior operations and analytics leadership roles.

## Features
- JSearch/RapidAPI job search and saved vacancy tracker.
- Explainable suitability score /100 plus separate keyword score.
- Editable session settings for target CTC, locations/work modes and priority roles.
- Apply / Review / Skip recommendations with score explanations.
- Apply recommendation requires manual eligibility Pass, score >=75, and salary not detected below target.
- Application statuses, notes, filtering and CSV export.
- Resume Studio: upload PDF/DOCX resume(s), compare with a saved vacancy or pasted JD, review keyword coverage by skill group, flag evidence-integrity checks, edit and export a review plan, and export a session review log.
- Duplicate detection and SQLite persistence.
- Custom SVG wordmark in assets/command_center_wordmark.svg.

## Configure API key
Set RAPIDAPI_KEY in Streamlit Community Cloud → App settings → Secrets:
```toml
RAPIDAPI_KEY = "your_rotated_key_here"
```
Or set the RAPIDAPI_KEY environment variable locally. Never commit .streamlit/secrets.toml, API keys, or jobs.db.

## Run locally
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Scoring rubric
- Role alignment: 25
- Domain fit: 20
- Seniority / leadership evidence: 15
- Transferable outcomes: 15
- Salary fit: 10
- Location / work mode: 10
- Technical relevance: 5

Apply: 75–100 only after manual eligibility Pass; Review: 55–74 and high-scoring roles with unresolved eligibility; Skip: below 55 or a confirmed mandatory disqualifier. Salary parsing only supports common LPA/lakh expressions.

## Resume Studio notes and limitations
- Supports text-based PDF and DOCX extraction. Scanned PDFs may not produce usable text.
- Keyword coverage is a small rule-based comparison, not an ATS score, a fit probability, or proof of eligibility.
- Missing keywords are prompts to investigate, not instructions to add unsupported claims.
- The current version generates an editable review plan, not a rewritten resume. It does not alter the uploaded source file or submit applications.
- Uploaded resumes and review history live in the active Streamlit session. Download review plans/logs for a durable copy; files may disappear when the session ends or app restarts.
- Durable resume storage, approved DOCX generation, and persistent application-to-resume version linking are planned follow-up work.

## Limitations
This is a rule-based decision-support tool, not a validated ATS score or hiring prediction. It cannot prove eligibility, fully interpret every JD, or confirm salary with employers. Verify the full vacancy. The app never auto-submits applications. Profile settings are session-based in this version.

## Persistence
SQLite files on Streamlit Cloud may be lost after restart or redeploy. Use an external database for durable history.
