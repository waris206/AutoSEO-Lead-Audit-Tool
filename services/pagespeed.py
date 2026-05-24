from typing import Any

import requests


PAGESPEED_ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"


def get_pagespeed_summary(url: str, api_key: str) -> dict[str, Any] | None:
    if not api_key:
        return None

    try:
        response = requests.get(
            PAGESPEED_ENDPOINT,
            params={"url": url, "key": api_key, "strategy": "mobile", "category": "performance"},
            timeout=20,
        )
        response.raise_for_status()
    except requests.RequestException:
        return {"error": "PageSpeed Insights check was unavailable."}

    data = response.json()
    lighthouse = data.get("lighthouseResult", {})
    categories = lighthouse.get("categories", {})
    performance = categories.get("performance", {}).get("score")
    audits = lighthouse.get("audits", {})

    return {
        "performance_score": round(performance * 100) if performance is not None else None,
        "first_contentful_paint": audits.get("first-contentful-paint", {}).get("displayValue"),
        "largest_contentful_paint": audits.get("largest-contentful-paint", {}).get("displayValue"),
    }

