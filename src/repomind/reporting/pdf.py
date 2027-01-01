from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from repomind.domain.models import AnalysisResult
from repomind.reporting.contracts import ReportContext, build_report_context


def ensure_pdf_available() -> None:
    """Fail before any report output is written when the optional extra is absent."""
    try:
        import reportlab.lib.colors  # noqa: F401
        import reportlab.lib.pagesizes  # noqa: F401
        import reportlab.lib.styles  # noqa: F401
        import reportlab.lib.units  # noqa: F401
        import reportlab.platypus  # noqa: F401
    except ImportError as error:
        raise RuntimeError(
            "PDF reporting requires ReportLab. Install with: pip install 'repomind[pdf]'"
        ) from error


def render_pdf_report(
    result: AnalysisResult, root: str | Path, output: str | Path,
    context: ReportContext | None = None,
) -> Path:
    """Write a compact PDF summary using the optional ReportLab dependency."""
    ensure_pdf_available()
    context = context or build_report_context(result, root)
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
    languages = context.languages
    internal = context.internal_dependencies
    findings = context.findings
    score = context.health_score
    summary = [
        ["Repository", escape(str(context.root))],
        ["Source files", str(len(result.files))],
        ["Total lines", str(context.total_lines)],
        ["Internal dependencies", str(len(internal))],
        ["Unresolved local imports", str(context.unresolved_import_count)],
        ["Python symbols", str(len(context.symbols))],
        ["Findings", str(len(findings))],
        ["Health score", f"{score}/100 ({context.health_label})"],
    ]
    table = Table(summary, colWidths=[42 * mm, 125 * mm])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#edf2f7")), ("GRID", (0, 0), (-1, -1), .35, colors.HexColor("#cbd5e1")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("PADDING", (0, 0), (-1, -1), 6)]))
    story.extend([table, Paragraph("Languages", styles["Heading2"])])
    if languages:
        story.extend(Paragraph(f"{escape(name)}: {count} file(s)", styles["RepoSmall"]) for name, count in languages)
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
    if context.module_metrics:
        rows = [["Python file", "Fan-in", "Fan-out", "Coupling"]]
        rows.extend(
            [escape(item.file_path), str(item.fan_in), str(item.fan_out), str(item.coupling_score)]
            for item in sorted(context.module_metrics, key=lambda value: (-value.coupling_score, value.file_path))
        )
        metrics = Table(rows, colWidths=[112 * mm, 18 * mm, 18 * mm, 19 * mm], repeatRows=1)
        metrics.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbe5ef")), ("GRID", (0, 0), (-1, -1), .35, colors.HexColor("#cbd5e1")), ("FONTSIZE", (0, 0), (-1, -1), 7), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story.append(metrics)
    else:
        story.append(Paragraph("No Python modules measured.", styles["RepoSmall"]))
    SimpleDocTemplate(str(destination), pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm, topMargin=18 * mm, bottomMargin=18 * mm).build(story)
    return destination.resolve()
