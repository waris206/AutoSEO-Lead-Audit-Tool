# AutoSEO Lead Audit Tool

AutoSEO Lead Audit Tool is a lightweight Flask lead-generation app for agencies and freelancers. A visitor enters a website URL and email address, the app checks public homepage SEO basics, creates a clean PDF report, saves the lead to CSV, and can email the report when SMTP is configured.

## Features

- Flask web app with a responsive HTML/CSS frontend.
- Safe URL and email validation.
- Fetches only the public homepage HTML with timeouts and controlled redirects.
- Parses HTML with BeautifulSoup.
- Checks page title, meta description, H1 count, image alt text, viewport, canonical, and robots meta tags.
- Optional Google PageSpeed Insights integration.
- Generates a concise 2-3 page PDF report with a placeholder logo, score, issues, and top 3 recommendations.
- Saves lead email, URL, timestamp, and score to `leads.csv`.
- Optional SMTP email delivery with agency BCC support.
- Focused tests for SEO parsing and score calculation.

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
python app.py
```

Open `http://127.0.0.1:5000`.

On macOS/Linux, activate the environment with:

```bash
source .venv/bin/activate
```

## Environment Variables

Create a `.env` file from `.env.example`.

```bash
FLASK_SECRET_KEY=change-me
PAGESPEED_API_KEY=

SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=
SMTP_USE_TLS=true
AGENCY_BCC_EMAIL=
```

PageSpeed is skipped gracefully when `PAGESPEED_API_KEY` is empty.

Email delivery is skipped unless `SMTP_HOST` and `SMTP_FROM_EMAIL` are configured. If `AGENCY_BCC_EMAIL` is set, the agency owner receives a blind copy of sent reports.

## Usage

1. Enter a public website URL, such as `https://example.com`.
2. Enter the lead email address.
3. Optionally tick email delivery if SMTP is configured.
4. Submit the form.
5. Review the score and issues on screen, download the generated PDF, and find the saved lead in `leads.csv`.

Generated reports are stored in `reports/`. Lead data is appended to `leads.csv`.

## Screenshots

Homepage form:

![AutoSEO homepage form](sample_reports/homepage-screenshot.png)

Add more screenshots after deploying:

- Homepage form
- Audit results page
- PDF report preview

## Deployment Notes

### Render

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Add `gunicorn>=22,<24` to `requirements.txt` if deploying with Gunicorn.
- Configure environment variables in the Render dashboard.

### Replit

- Install dependencies from `requirements.txt`.
- Run `python app.py`.
- Store secrets in Replit Secrets rather than committing `.env`.

### cPanel Alternative

For shared hosting, use a Python application setup if available, install `requirements.txt`, point the app entry to `app:app`, and configure environment variables through the host panel. If the host does not support Flask apps directly, deploy on Render, Railway, Fly.io, or a small VPS.

## Tests

```bash
python -m pytest
```

## Disclaimer

This tool audits public homepage HTML only. It does not crawl private pages, log into websites, perform a complete technical SEO crawl, review backlinks, inspect analytics, or guarantee rankings.
