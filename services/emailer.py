import smtplib
from email.message import EmailMessage
from pathlib import Path


def smtp_is_configured(config: object) -> bool:
    return all(
        [
            _get(config, "SMTP_HOST", ""),
            _get(config, "SMTP_FROM_EMAIL", ""),
        ]
    )


def send_report_email(config: object, recipient: str, pdf_path: Path, website_url: str) -> bool:
    if not smtp_is_configured(config):
        return False

    message = EmailMessage()
    message["Subject"] = "Your SEO audit report"
    message["From"] = _get(config, "SMTP_FROM_EMAIL")
    message["To"] = recipient
    bcc = _get(config, "AGENCY_BCC_EMAIL", "")
    if bcc:
        message["Bcc"] = bcc
    message.set_content(
        f"Thanks for requesting an SEO audit for {website_url}.\n\n"
        "Your PDF report is attached.\n\n"
        "This automated audit reviews public homepage signals only."
    )

    message.add_attachment(
        pdf_path.read_bytes(),
        maintype="application",
        subtype="pdf",
        filename=pdf_path.name,
    )

    with smtplib.SMTP(_get(config, "SMTP_HOST"), _get(config, "SMTP_PORT", 587), timeout=20) as smtp:
        if _get(config, "SMTP_USE_TLS", True):
            smtp.starttls()
        username = _get(config, "SMTP_USERNAME", "")
        password = _get(config, "SMTP_PASSWORD", "")
        if username:
            smtp.login(username, password)
        smtp.send_message(message)
    return True


def _get(config: object, key: str, default: object = None) -> object:
    if isinstance(config, dict):
        return config.get(key, default)
    return getattr(config, key, default)
