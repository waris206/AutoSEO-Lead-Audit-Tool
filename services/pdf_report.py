from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from services.audit import SEOAuditResult


def build_pdf_report(result: SEOAuditResult, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    hostname = urlparse(result.url).hostname or "website"
    safe_host = "".join(char if char.isalnum() else "-" for char in hostname).strip("-")
    filename = f"seo-audit-{safe_host}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}.pdf"
    path = output_dir / filename
    write_pdf(result, path)
    return path


def write_pdf(result: SEOAuditResult, path: Path) -> None:
    doc = SimpleDocTemplate(
        str(path),
        pagesize=LETTER,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )
    styles = getSampleStyleSheet()
    story = []

    story.append(_logo_table())
    story.append(Spacer(1, 0.15 * inch))
    story.append(Paragraph("SEO Homepage Audit", styles["Title"]))
    story.append(Paragraph(result.url, styles["BodyText"]))
    story.append(Spacer(1, 0.15 * inch))

    score_color = colors.HexColor("#157f5f") if result.score >= 80 else colors.HexColor("#b26a00") if result.score >= 60 else colors.HexColor("#b42318")
    score_table = Table(
        [[Paragraph(f"<b>{result.score}/100</b>", styles["Title"]), Paragraph("Overall SEO readiness score", styles["Heading3"])]],
        colWidths=[1.5 * inch, 4.5 * inch],
    )
    score_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), score_color),
                ("TEXTCOLOR", (0, 0), (0, 0), colors.white),
                ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#eef3f8")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#ccd6e0")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    story.append(score_table)
    story.append(Spacer(1, 0.18 * inch))

    checks = [
        ["Page title", _status(result.title and 30 <= result.title_length <= 60), f"{result.title_length} characters"],
        ["Meta description", _status(result.meta_description and 70 <= result.meta_description_length <= 160), f"{result.meta_description_length} characters"],
        ["H1 heading", _status(result.h1_count == 1), f"{result.h1_count} found"],
        ["Image alt text", _status(result.images_missing_alt == 0), f"{result.images_missing_alt} missing of {result.images_total} images"],
        ["Mobile viewport", _status(result.has_viewport), "Present" if result.has_viewport else "Missing"],
        ["Canonical tag", _status(result.has_canonical), "Present" if result.has_canonical else "Missing"],
        ["Robots meta tag", _status(result.has_robots_meta), "Present" if result.has_robots_meta else "Missing"],
    ]
    if result.pagespeed:
        speed = result.pagespeed.get("performance_score")
        checks.append(["PageSpeed mobile", _status(speed is not None and speed >= 75), f"{speed}/100" if speed is not None else result.pagespeed.get("error", "Skipped")])

    story.append(Paragraph("Audit Snapshot", styles["Heading2"]))
    table = Table([["Check", "Status", "Detail"]] + checks, colWidths=[2.1 * inch, 1.2 * inch, 3.0 * inch])
    table.setStyle(_table_style())
    story.append(table)
    story.append(Spacer(1, 0.18 * inch))

    story.append(Paragraph("Issues Found", styles["Heading2"]))
    if result.issues:
        for issue in result.issues[:9]:
            story.append(Paragraph(f"- {_escape(issue)}", styles["BodyText"]))
    else:
        story.append(Paragraph("No major homepage SEO issues were detected in this lightweight audit.", styles["BodyText"]))
    story.append(Spacer(1, 0.15 * inch))

    story.append(Paragraph("Top 3 Recommendations", styles["Heading2"]))
    for index, recommendation in enumerate(result.recommendations[:3], start=1):
        story.append(Paragraph(f"{index}. {_escape(recommendation)}", styles["BodyText"]))

    story.append(Spacer(1, 0.2 * inch))
    story.append(Paragraph("Disclaimer: This report audits public homepage HTML only. It is not a full technical SEO crawl, backlink audit, analytics review, or ranking guarantee.", styles["Italic"]))

    doc.build(story)


def _logo_table() -> Table:
    table = Table([["AUTOSEO", "Lead Audit Tool"]], colWidths=[1.35 * inch, 4.7 * inch])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#12343b")),
                ("TEXTCOLOR", (0, 0), (0, 0), colors.white),
                ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#f2f7f6")),
                ("TEXTCOLOR", (1, 0), (1, 0), colors.HexColor("#12343b")),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#d8e3e0")),
                ("PADDING", (0, 0), (-1, -1), 10),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
            ]
        )
    )
    return table


def _table_style() -> TableStyle:
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#12343b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#ccd6e0")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7fafc")]),
            ("PADDING", (0, 0), (-1, -1), 7),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]
    )


def _status(ok: bool) -> str:
    return "Pass" if ok else "Needs work"


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
