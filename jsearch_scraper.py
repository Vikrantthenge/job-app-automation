import requests

def fetch_jobs_jsearch(keyword, location, api_key, max_results=10):
    """Fetch job listings from JSearch through RapidAPI."""
    if not api_key:
        raise ValueError("RapidAPI key is missing.")
    url = "https://jsearch.p.rapidapi.com/search"
    params = {"query": f"{keyword} in {location}", "num_pages": max(1, min(10, (int(max_results) + 9) // 10))}
    headers = {"X-RapidAPI-Key": api_key, "X-RapidAPI-Host": "jsearch.p.rapidapi.com"}
    try:
        response = requests.get(url, headers=headers, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.Timeout as exc:
        raise RuntimeError("JSearch timed out. Try again.") from exc
    except requests.exceptions.RequestException as exc:
        raise RuntimeError(f"JSearch request failed: {exc}") from exc
    except ValueError as exc:
        raise RuntimeError("JSearch returned invalid JSON.") from exc
    jobs = []
    for item in data.get("data", [])[:int(max_results)]:
        company = item.get("employer_name") or "Unknown"
        link = item.get("job_apply_link") or item.get("job_google_link") or ""
        jobs.append({
            "title": item.get("job_title") or "Untitled role",
            "company": company, "company_name": company,
            "location": item.get("job_city") or item.get("job_location") or location,
            "link": link, "job_apply_link": link,
            "job_google_link": item.get("job_google_link") or "",
            "description": item.get("job_description") or "",
            "employment_type": item.get("job_employment_type") or "",
            "posted_at": item.get("job_posted_at_datetime_utc") or "",
            "is_remote": item.get("job_is_remote", False),
        })
    return jobs
