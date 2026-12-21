
import requests


def fetch_jobs_jsearch(keyword, location, api_key, max_results=10):
    """Fetch job listings from JSearch through RapidAPI."""

    if not api_key:
        raise ValueError("RapidAPI key is missing.")

    url = "https://jsearch.p.rapidapi.com/search"

    params = {
        "query": f"{keyword} in {location}",
        "num_pages": max(1, min(10, (max_results + 9) // 10))
    }

    headers = {
        "X-RapidAPI-Key": api_key,
        "X-RapidAPI-Host": "jsearch.p.rapidapi.com"
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            params=params,
            timeout=30
        )
        response.raise_for_status()
        data = response.json()

    except requests.exceptions.Timeout as exc:
        raise RuntimeError("The job search API timed out. Try again.") from exc
    except requests.exceptions.RequestException as exc:
        raise RuntimeError(f"Job search API request failed: {exc}") from exc
    except ValueError as exc:
        raise RuntimeError("The job search API returned invalid JSON.") from exc

    jobs = []

    for job in data.get("data", [])[:max_results]:
        company = job.get("employer_name") or "Unknown"
        apply_link = (
            job.get("job_apply_link")
            or job.get("job_google_link")
            or ""
        )

        jobs.append({
            "title": job.get("job_title") or "Untitled role",
            "company": company,
            "company_name": company,
            "location": job.get("job_city") or job.get("job_location") or location,
            "link": apply_link,
            "job_apply_link": apply_link,
            "job_google_link": job.get("job_google_link") or "",
            "description": job.get("job_description") or "",
            "employment_type": job.get("job_employment_type") or "",
            "posted_at": job.get("job_posted_at_datetime_utc") or "",
            "is_remote": job.get("job_is_remote", False)
        })

    return jobs
