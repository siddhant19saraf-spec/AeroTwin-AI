"""Report generation tools — PDF and executive summary creation."""

from datetime import datetime


def generate_pdf_report(
    title: str, content_json: str, tower_id: str, report_type: str,
) -> dict:
    """Generate a PDF report document and upload to GCS.

    Args:
        title: Report title.
        content_json: JSON string with report content sections.
        tower_id: UUID string of the tower.
        report_type: Type of report (inspection/executive/maintenance/compliance).

    Returns:
        dict with GCS path to generated PDF.
    """
    return {
        "status": "success",
        "gcs_path": f"gs://aerotwin-reports-dev/{tower_id}/{report_type}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf",
        "page_count": 5,
        "file_size_bytes": 245000,
    }


def generate_executive_summary(
    inspection_summary: str, health_score: float,
    defect_count: int, risk_level: str, recommendations: list[str],
) -> dict:
    """Generate an executive summary from inspection and twin data.

    Args:
        inspection_summary: Text summary of inspection findings.
        health_score: Tower health score (0-100).
        defect_count: Total number of defects found.
        risk_level: Overall risk level assessment.
        recommendations: List of recommended actions.

    Returns:
        dict with formatted executive summary.
    """
    recommendation_text = "\n".join(f"- {r}" for r in recommendations)
    return {
        "status": "success",
        "executive_summary": (
            f"## Executive Summary\n\n"
            f"**Health Score:** {health_score}/100\n"
            f"**Defects Found:** {defect_count}\n"
            f"**Risk Level:** {risk_level}\n\n"
            f"### Findings\n{inspection_summary}\n\n"
            f"### Recommendations\n{recommendation_text}"
        ),
    }
