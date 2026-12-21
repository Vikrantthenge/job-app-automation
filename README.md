# Job Search Command Center

Streamlit job-search and decision-support app for senior operations and analytics leadership roles.

## Features
- JSearch/RapidAPI job search and saved vacancy tracker.
- Explainable suitability score /100 plus separate keyword score.
- Editable session settings for target CTC, locations/work modes and priority roles.
- Apply / Review / Skip recommendations with score explanations.
- Apply recommendation requires manual eligibility Pass, score >=75, and salary not detected below target.
- Application statuses, notes, filtering and CSV export.
- Duplicate detection and SQLite persistence.
- Custom SVG logo in assets/command_center_logo.svg.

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

## Limitations
This is a rule-based heuristic, not a validated ATS score or hiring prediction. It cannot prove eligibility, fully interpret every JD, or confirm salary with employers. Verify the full vacancy. The app never auto-submits applications. Profile settings are session-based in this version.

## Persistence
SQLite files on Streamlit Cloud may be lost after restart or redeploy. Use an external database for durable history.
