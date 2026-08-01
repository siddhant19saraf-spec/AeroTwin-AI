"""Executive export engine — PDF (WeasyPrint), Excel (openpyxl), CSV, JSON.

Produces byte streams for report downloads and async export jobs.
PDF reports are rendered from Jinja2 templates in app/executive/templates.
"""

import csv
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

TEMPLATES_DIR = Path(__file__).parent / "templates"

EXPORT_FORMATS = ("pdf", "xlsx", "csv", "json")

CONTENT_TYPES = {
    "pdf": "application/pdf",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv",
    "json": "application/json",
}


class ExportError(Exception):
    """Raised when an export cannot be produced."""


def _jinja_env() -> Any:
    import jinja2

    loader = jinja2.FileSystemLoader(searchpath=str(TEMPLATES_DIR))
    return jinja2.Environment(loader=loader, autoescape=False)


def render_html(template_name: str, context: dict) -> str:
    """Render a Jinja2 template to an HTML string."""
    import jinja2

    env = _jinja_env()
    try:
        template = env.get_template(template_name)
    except jinja2.TemplateNotFound as exc:
        raise ExportError(f"Template '{template_name}' not found") from exc
    return template.render(**context)


def generate_pdf(template_name: str, context: dict) -> tuple[bytes, int]:
    """Render a template to PDF bytes. Returns (bytes, page_count).

    Raises ExportError if WeasyPrint cannot render (e.g. missing system
    libraries on the host).
    """
    try:
        from weasyprint import HTML
    except ImportError as exc:
        raise ExportError(f"WeasyPrint unavailable: {exc}") from exc

    html_content = render_html(template_name, context)
    try:
        pdf_bytes = HTML(string=html_content).write_pdf()
    except Exception as exc:
        raise ExportError(f"PDF render failed: {exc}") from exc
    return pdf_bytes, _estimate_page_count(pdf_bytes)


def _estimate_page_count(pdf_bytes: bytes) -> int:
    try:
        return pdf_bytes.count(b"/Type /Page") - pdf_bytes.count(b"/Type /Pages")
    except Exception:
        return 1


def generate_excel(sheets: dict[str, list[dict[str, Any]]], title: str = "Report") -> bytes:
    """Generate an .xlsx workbook from {sheet_name: [row dicts]}."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError as exc:
        raise ExportError(f"openpyxl unavailable: {exc}") from exc

    wb = Workbook()
    wb.remove(wb.active)

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")

    for sheet_name, rows in sheets.items():
        ws = wb.create_sheet(title=sheet_name[:31])
        if not rows:
            continue
        headers = list(rows[0].keys())
        for col_idx, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col_idx, value=str(header))
            cell.font = header_font
            cell.fill = header_fill
        for row_idx, row in enumerate(rows, start=2):
            for col_idx, header in enumerate(headers, start=1):
                value = row.get(header)
                if isinstance(value, (dict, list)):
                    value = json.dumps(value, default=str)
                elif isinstance(value, datetime):
                    value = value.isoformat()
                ws.cell(row=row_idx, column=col_idx, value=value)
        for col_idx, header in enumerate(headers, start=1):
            width = min(max(len(str(header)), 12), 48)
            ws.column_dimensions[get_column_letter(col_idx)].width = width
        ws.freeze_panes = "A2"

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def generate_csv(rows: list[dict[str, Any]]) -> bytes:
    """Generate a UTF-8 CSV byte string from row dicts."""
    if not rows:
        return b""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    for row in rows:
        cleaned = {
            k: (json.dumps(v, default=str) if isinstance(v, (dict, list)) else v)
            for k, v in row.items()
        }
        writer.writerow(cleaned)
    return buffer.getvalue().encode("utf-8")


def generate_json(data: Any) -> bytes:
    """Serialize data to UTF-8 JSON bytes."""
    return json.dumps(data, default=str, indent=2).encode("utf-8")


def export_bytes(
    data: dict[str, Any] | list[dict[str, Any]],
    fmt: str,
    template_name: str | None = None,
    sheets: dict[str, list[dict[str, Any]]] | None = None,
) -> tuple[bytes, str]:
    """Dispatch export generation by format.

    Args:
        data: Base data for json/csv exports or template context for pdf.
        fmt: One of pdf|xlsx|csv|json.
        template_name: Jinja2 template for pdf exports.
        sheets: Sheet definitions for xlsx exports.

    Returns:
        (bytes, content_type).
    """
    fmt = fmt.lower()
    if fmt not in EXPORT_FORMATS:
        raise ExportError(f"Unsupported format '{fmt}'. Use one of {EXPORT_FORMATS}")

    if fmt == "json":
        return generate_json(data), CONTENT_TYPES["json"]
    if fmt == "csv":
        rows = data if isinstance(data, list) else [data]
        return generate_csv(rows), CONTENT_TYPES["csv"]
    if fmt == "xlsx":
        return generate_excel(sheets or _flatten_for_excel(data), "Report"), CONTENT_TYPES["xlsx"]
    if fmt == "pdf":
        if not template_name:
            raise ExportError("Template name required for PDF export")
        pdf_bytes, _ = generate_pdf(template_name, data)
        return pdf_bytes, CONTENT_TYPES["pdf"]
    raise ExportError(f"Unsupported format '{fmt}'")


def _flatten_for_excel(data: dict[str, Any] | list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Turn nested data into a single flat sheet of primitive rows."""
    rows = data if isinstance(data, list) else [data]
    flat: list[dict[str, Any]] = []
    for row in rows:
        item: dict[str, Any] = {}
        for key, value in row.items():
            if isinstance(value, (dict, list)):
                item[key] = json.dumps(value, default=str)
            else:
                item[key] = value
        flat.append(item)
    return {"Data": flat}


def save_export(
    file_bytes: bytes,
    fmt: str,
    report_id: str,
    subdir: str = "executive",
) -> str:
    """Persist export bytes to local storage (data/exports). Returns path."""
    ext = "pdf" if fmt == "pdf" else fmt
    export_dir = Path("data") / "exports" / subdir
    export_dir.mkdir(parents=True, exist_ok=True)
    path = export_dir / f"{report_id}.{ext}"
    path.write_bytes(file_bytes)
    return str(path)


def load_export(path: str) -> bytes | None:
    """Load export bytes from a stored path."""
    try:
        return Path(path).read_bytes()
    except (OSError, ValueError):
        return None


def export_filename(report_type: str, fmt: str, ts: datetime | None = None) -> str:
    ts = ts or datetime.now(UTC)
    ext = "pdf" if fmt == "pdf" else fmt
    return f"aerotwin_{report_type}_{ts.strftime('%Y%m%d_%H%M%S')}.{ext}"
