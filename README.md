# Job Search Command Center

Streamlit job search and assessment app for senior operations and analytics leadership roles in India.

## Included
- JSearch/RapidAPI job search with timeout and API error handling.
- Suitability score /100 plus a separate keyword score.
- Salary fit estimate for simple LPA/lakh expressions.
- Mandatory eligibility remains Unknown until manually verified against the full job description.
- Saved-job tracker with status, notes, filtering and CSV export.
- Duplicate detection and SQLite persistence.

## Configure the API key
Set `RAPIDAPI_KEY` in Streamlit Community Cloud → App settings → Secrets:
```toml
RAPIDAPI_KEY = "your_rotated_key_here"
```
Or set the `RAPIDAPI_KEY` environment variable locally. Never commit `.streamlit/secrets.toml`, API keys, or `jobs.db`.

## Run locally
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Scoring limitations
This is a transparent keyword heuristic, not a genuine ATS score or hiring prediction. It may misread salary text and cannot confirm experience, qualifications, shift preference, location or other mandatory criteria. Verify the full JD. The app never auto-submits applications. The Apply recommendation is only assigned after manual eligibility Pass, score ≥70, and salary not detected below target.

## Persistence note
SQLite is convenient locally, but local files on Streamlit Cloud can be lost after a redeploy or restart. Use an external database if durable cross-deployment tracking is required.
