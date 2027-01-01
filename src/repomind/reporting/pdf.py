from __future__ import annotations

from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

from repomind.analysis.health import calculate_health_score, health_label
from repomind.domain.models import AnalysisResult


def render_pdf_report(result: AnalysisResult, root: str | Path, output: str | Path) -> Path:
    """Write a compact PDF summary using the optional ReportLab dependency."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import mm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError as error:
        raise RuntimeError("PDF reporting requires ReportLab. Install with: pip install 'repomind[pdf]'") from error

    destination = Path(output).expanduser()
    destination.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="RepoSmall", parent=styles["BodyText"], fontSize=8, leading=10))
    story = [Paragraph("RepoMind analysis report", styles["Title"]), Spacer(1, 5 * mm)]
    languages = Counter(item.language for item in result.files)
    internal = [item for item in result.dependencies if item.kind == "internal-python-import"]
    findings = sorted(result.findings, key=lambda item: (item.file_path, item.line or 0, item.rule_id))
    score = calculate_health_score(result)
    summary = [
        ["Repository", escape(str(Path(root).expanduser().resolve()))],
        ["Source files", str(len(result.files))],
        ["Total lines", str(sum(item.line_count for item in result.files))],
        ["Internal dependencies", str(len(internal))],
        ["Python symbols", str(len(result.symbols))],
        ["Findings", str(len(findings))],
        ["Health score", f"{score}/100 ({health_label(score)})"],
    ]
    table = Table(summary, colWidths=[42 * mm, 125 * mm])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#edf2f7")), ("GRID", (0, 0), (-1, -1), .35, colors.HexColor("#cbd5e1")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 6)]))
    story.extend([table, Paragraph("Languages", styles["Heading2"])])
    if languages:
        story.extend(Paragraph(f"{escape(name)}: {count} file(s)", styles["RepoSmall"]) for name, count in sorted(languages.items()))
    else:
        story.append(Paragraph("No supported source files found.", styles["RepoSmall"]))
    story.append(Paragraph("Findings", styles["Heading2"]))
    for finding in findings:
        location = f":{finding.line}" if finding.line else ""
        story.append(Paragraph(f"<b>{escape(finding.severity.upper())} {escape(finding.rule_id)}</b> {escape(finding.file_path + location)} — {escape(finding.message)}", styles["RepoSmall"]))
        story.append(Spacer(1, 2 * mm))
    if not findings:
        story.append(Paragraph("No findings.", styles["RepoSmall"]))
    story.append(Paragraph("Module coupling", styles["Heading2"]))
    if result.module_metrics:
        rows = [["Python file", "Fan-in", "Fan-out"]]
        rows.extend([escape(item.file_path), str(item.fan_in), str(item.fan_out)] for item in sorted(result.module_metrics, key=lambda item: item.file_path))
        metrics = Table(rows, colWidths=[125 * mm, 20 * mm, 22 * mm], repeatRows=1)
        metrics.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbe5ef")), ("GRID", (0, 0), (-1, -1), .35, colors.HexColor("#cbd5e1")), ("FONTSIZE", (0, 0), (-1, -1), 7), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story.append(metrics)
    else:
        story.append(Paragraph("No Python modules measured.", styles["RepoSmall"]))
    SimpleDocTemplate(str(destination), pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm, topMargin=18 * mm, bottomMargin=18 * mm).build(story)
    return destination.resolve()
