from pathlib import Path

import requests
from flask import Flask, flash, redirect, render_template, request, send_file, url_for

from config import Config
from services.audit import run_audit
from services.emailer import send_report_email
from services.lead_store import save_lead
from services.pagespeed import get_pagespeed_summary
from services.pdf_report import build_pdf_report
from services.validators import ValidationError, normalize_homepage_url, validate_email


def create_app(config_class: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    Path(app.config["REPORTS_DIR"]).mkdir(parents=True, exist_ok=True)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/audit")
    def audit():
        website_url = request.form.get("website_url", "")
        email = request.form.get("email", "")
        send_email = request.form.get("send_email") == "on"

        try:
            cleaned_email = validate_email(email)
            normalized_url = normalize_homepage_url(website_url)
            pagespeed = get_pagespeed_summary(normalized_url, app.config.get("PAGESPEED_API_KEY", ""))
            result = run_audit(normalized_url, pagespeed=pagespeed)
            pdf_path = build_pdf_report(result, Path(app.config["REPORTS_DIR"]))
            save_lead(Path(app.config["LEADS_CSV_PATH"]), cleaned_email, result.url, result.score)

            email_sent = False
            email_error = ""
            if send_email:
                try:
                    email_sent = send_report_email(app.config, cleaned_email, pdf_path, result.url)
                    if not email_sent:
                        email_error = "SMTP is not configured, so the PDF was created but not emailed."
                except Exception:
                    email_error = "The PDF was created, but email delivery failed. Check SMTP settings."

            return render_template(
                "report.html",
                result=result,
                email=cleaned_email,
                pdf_filename=pdf_path.name,
                email_sent=email_sent,
                email_error=email_error,
            )
        except ValidationError as exc:
            flash(str(exc), "error")
        except requests.RequestException as exc:
            flash(f"Could not fetch the public homepage: {exc}", "error")
        except Exception:
            flash("Something went wrong while creating the audit. Please try another public website.", "error")

        return redirect(url_for("index"))

    @app.get("/reports/<path:filename>")
    def download_report(filename: str):
        reports_dir = Path(app.config["REPORTS_DIR"]).resolve()
        pdf_path = (reports_dir / filename).resolve()
        if reports_dir not in pdf_path.parents and pdf_path != reports_dir:
            flash("Invalid report path.", "error")
            return redirect(url_for("index"))
        return send_file(pdf_path, as_attachment=True, download_name=pdf_path.name)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)

