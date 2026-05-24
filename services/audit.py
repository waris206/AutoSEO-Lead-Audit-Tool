from dataclasses import dataclass, field
from typing import Any

import requests
from bs4 import BeautifulSoup

from services.validators import ValidationError, validate_public_http_url, validate_public_redirect_url


REQUEST_TIMEOUT_SECONDS = 12
USER_AGENT = "AutoSEOLeadAudit/1.0 (+public homepage SEO checker)"


@dataclass
class SEOAuditResult:
    url: str
    title: str = ""
    title_length: int = 0
    meta_description: str = ""
    meta_description_length: int = 0
    h1_count: int = 0
    h1_texts: list[str] = field(default_factory=list)
    images_total: int = 0
    images_missing_alt: int = 0
    has_viewport: bool = False
    has_canonical: bool = False
    has_robots_meta: bool = False
    score: int = 0
    issues: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)
    pagespeed: dict[str, Any] | None = None


def fetch_homepage_html(url: str) -> tuple[str, str]:
    current_url = validate_public_http_url(url)
    headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"}

    with requests.Session() as session:
        for _ in range(5):
            response = session.get(
                current_url,
                headers=headers,
                timeout=REQUEST_TIMEOUT_SECONDS,
                allow_redirects=False,
            )

            if response.is_redirect:
                location = response.headers.get("Location")
                if not location:
                    raise ValidationError("The website redirected without a valid location.")
                current_url = requests.compat.urljoin(current_url, location)
                current_url = validate_public_redirect_url(current_url)
                continue

            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "")
            if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
                raise ValidationError("The homepage did not return HTML content.")
            return response.text, response.url

    raise ValidationError("The website redirected too many times.")


def audit_html(html: str, url: str) -> SEOAuditResult:
    soup = BeautifulSoup(html or "", "html.parser")
    result = SEOAuditResult(url=url)

    title_tag = soup.find("title")
    result.title = title_tag.get_text(" ", strip=True) if title_tag else ""
    result.title_length = len(result.title)

    description_tag = soup.find("meta", attrs={"name": lambda value: value and value.lower() == "description"})
    result.meta_description = description_tag.get("content", "").strip() if description_tag else ""
    result.meta_description_length = len(result.meta_description)

    h1_tags = soup.find_all("h1")
    result.h1_count = len(h1_tags)
    result.h1_texts = [tag.get_text(" ", strip=True) for tag in h1_tags if tag.get_text(" ", strip=True)]

    images = soup.find_all("img")
    result.images_total = len(images)
    result.images_missing_alt = sum(1 for image in images if not image.get("alt", "").strip())

    result.has_viewport = soup.find("meta", attrs={"name": lambda value: value and value.lower() == "viewport"}) is not None
    result.has_canonical = soup.find("link", attrs={"rel": lambda value: _rel_contains(value, "canonical")}) is not None
    result.has_robots_meta = soup.find("meta", attrs={"name": lambda value: value and value.lower() == "robots"}) is not None

    result.issues = build_issue_list(result)
    result.recommendations = build_recommendations(result)
    result.score = calculate_score(result)
    return result


def run_audit(url: str, pagespeed: dict[str, Any] | None = None) -> SEOAuditResult:
    html, final_url = fetch_homepage_html(url)
    result = audit_html(html, final_url)
    result.pagespeed = pagespeed
    if pagespeed and pagespeed.get("performance_score") is not None:
        performance = int(pagespeed["performance_score"])
        if performance < 50:
            result.issues.append("PageSpeed performance score is low.")
            result.score = max(0, result.score - 10)
        elif performance < 75:
            result.score = max(0, result.score - 5)
        result.recommendations = build_recommendations(result)
    return result


def calculate_score(result: SEOAuditResult) -> int:
    score = 100

    if not result.title:
        score -= 20
    elif not 30 <= result.title_length <= 60:
        score -= 8

    if not result.meta_description:
        score -= 20
    elif not 70 <= result.meta_description_length <= 160:
        score -= 8

    if result.h1_count == 0:
        score -= 15
    elif result.h1_count > 1:
        score -= 8

    if result.images_total:
        missing_ratio = result.images_missing_alt / result.images_total
        if missing_ratio == 1:
            score -= 12
        elif missing_ratio >= 0.5:
            score -= 8
        elif result.images_missing_alt:
            score -= 4

    if not result.has_viewport:
        score -= 10
    if not result.has_canonical:
        score -= 8
    if not result.has_robots_meta:
        score -= 5

    return max(0, min(100, score))


def build_issue_list(result: SEOAuditResult) -> list[str]:
    issues = []
    if not result.title:
        issues.append("Missing page title.")
    elif result.title_length < 30:
        issues.append("Page title is shorter than the recommended 30-60 characters.")
    elif result.title_length > 60:
        issues.append("Page title is longer than the recommended 30-60 characters.")

    if not result.meta_description:
        issues.append("Missing meta description.")
    elif result.meta_description_length < 70:
        issues.append("Meta description is shorter than the recommended 70-160 characters.")
    elif result.meta_description_length > 160:
        issues.append("Meta description is longer than the recommended 70-160 characters.")

    if result.h1_count == 0:
        issues.append("Missing H1 heading.")
    elif result.h1_count > 1:
        issues.append(f"Found {result.h1_count} H1 headings; most pages should use one clear H1.")

    if result.images_missing_alt:
        issues.append(f"{result.images_missing_alt} of {result.images_total} images are missing alt text.")
    if not result.has_viewport:
        issues.append("Missing viewport meta tag for mobile-friendly rendering.")
    if not result.has_canonical:
        issues.append("Missing canonical link tag.")
    if not result.has_robots_meta:
        issues.append("Missing robots meta tag.")
    return issues


def build_recommendations(result: SEOAuditResult) -> list[str]:
    recommendations = []
    if not result.title or not 30 <= result.title_length <= 60:
        recommendations.append("Write a specific page title around 30-60 characters that includes the primary service and location or audience.")
    if not result.meta_description or not 70 <= result.meta_description_length <= 160:
        recommendations.append("Add a plain-English meta description around 70-160 characters that explains the offer and gives people a reason to click.")
    if result.h1_count != 1:
        recommendations.append("Use one clear H1 that matches the main topic of the homepage.")
    if result.images_missing_alt:
        recommendations.append("Add descriptive alt text to important images so search engines and assistive technology can understand them.")
    if not result.has_viewport:
        recommendations.append("Add a viewport meta tag so the page scales correctly on phones.")
    if not result.has_canonical:
        recommendations.append("Add a canonical URL to help search engines understand the preferred homepage address.")
    if result.pagespeed and result.pagespeed.get("performance_score") is not None and result.pagespeed["performance_score"] < 75:
        recommendations.append("Improve loading speed by compressing images, reducing unused scripts, and enabling caching.")

    if not recommendations:
        recommendations.append("Keep metadata, headings, image alt text, and technical tags reviewed whenever the homepage changes.")
    return recommendations[:3]


def _rel_contains(value: Any, token: str) -> bool:
    if isinstance(value, list):
        return token in [item.lower() for item in value]
    return bool(value and token in str(value).lower().split())
