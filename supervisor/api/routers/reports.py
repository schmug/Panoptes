"""
Report generation endpoints.

Provides REST API for generating and retrieving session reports in various formats
(CSV, PDF, DOCX). Reports include executive summaries, findings, instance activity,
and timelines.
"""

from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from ..registry import registry
from ..validation import validate_id
from ...report import ReportGenerator, ReportDataAggregator


def _get_session_dir(session_id: str) -> Path:
    """Get session directory, checking both naming conventions."""
    # Validate session_id against path traversal attacks
    validate_id(session_id, "session_id")

    logs_base = Path("./logs").resolve()

    orchestrator = registry.get_session(session_id)
    if orchestrator:
        # Validate that orchestrator's session_dir is within logs_base
        session_dir = orchestrator.session_dir.resolve()
        if not str(session_dir).startswith(str(logs_base)):
            raise HTTPException(status_code=400, detail="Invalid session directory")
        return orchestrator.session_dir

    # Check standard naming
    session_dir = (logs_base / f"supervisor_{session_id}").resolve()
    if not str(session_dir).startswith(str(logs_base)):
        raise HTTPException(status_code=400, detail="Invalid session directory")
    if session_dir.exists():
        return session_dir

    # Check alternative naming
    alt_dir = (logs_base / f"supervisor_session_{session_id}").resolve()
    if not str(alt_dir).startswith(str(logs_base)):
        raise HTTPException(status_code=400, detail="Invalid session directory")
    if alt_dir.exists():
        return alt_dir

    # Check if session_id is already a full directory name
    full_dir = (logs_base / session_id).resolve()
    if not str(full_dir).startswith(str(logs_base)):
        raise HTTPException(status_code=400, detail="Invalid session directory")
    if full_dir.exists():
        return full_dir

    raise HTTPException(status_code=404, detail="Session not found")


router = APIRouter()


@router.get("/sessions/{session_id}/report", tags=["Reports"])
async def get_report(
    session_id: str,
    format: Literal["csv", "pdf", "docx"] = Query(
        default="pdf",
        description="Report format: csv, pdf, or docx",
    ),
):
    """
    Generate and download a session report.

    Generates a report in the specified format containing:
    - Executive Summary
    - Session Details (config, models, duration)
    - Findings (vulnerabilities/flags with evidence)
    - Instance Activity
    - Timeline
    """
    validate_id(session_id, "session_id")
    session_dir = _get_session_dir(session_id)

    # Check if report already exists
    reports_dir = session_dir / "reports"
    ext_map = {"csv": "csv", "pdf": "pdf", "docx": "docx"}
    report_file = reports_dir / f"session_report.{ext_map[format]}"

    # Generate if not exists or regenerate
    if not report_file.exists():
        try:
            generator = ReportGenerator(session_dir)
            report_file = await generator.generate(format)
        except ImportError as e:
            raise HTTPException(
                status_code=500,
                detail=f"Missing dependency for {format} generation: {e}",
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to generate report: {e}",
            )

    # Set appropriate media type
    media_types = {
        "csv": "text/csv",
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }

    return FileResponse(
        path=str(report_file),
        media_type=media_types[format],
        filename=f"artemis_report_{session_id}.{ext_map[format]}",
    )


@router.post("/sessions/{session_id}/report/generate", tags=["Reports"])
async def generate_report(
    session_id: str,
    formats: list[Literal["csv", "pdf", "docx"]] = Query(
        default=["csv", "pdf", "docx"],
        description="Report formats to generate",
    ),
):
    """
    Generate reports in specified formats.

    Triggers report generation and returns paths to generated files.
    """
    validate_id(session_id, "session_id")
    session_dir = _get_session_dir(session_id)

    try:
        generator = ReportGenerator(session_dir)
        aggregator = ReportDataAggregator(session_dir)

        # Aggregate data once
        data = await aggregator.aggregate()

        # Generate requested formats
        results: dict[str, str] = {}
        errors: dict[str, str] = {}

        for fmt in formats:
            try:
                report_path = await generator.generate(fmt, data)
                results[fmt] = str(report_path)
            except Exception as e:
                errors[fmt] = str(e)

        return {
            "status": "completed",
            "generated": results,
            "errors": errors if errors else None,
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate reports: {e}",
        )


@router.get("/sessions/{session_id}/report/data", tags=["Reports"])
async def get_report_data(session_id: str):
    """
    Get aggregated session data used for report generation.

    Returns the raw data structure without generating a file.
    Useful for custom report rendering or debugging.
    """
    validate_id(session_id, "session_id")
    session_dir = _get_session_dir(session_id)

    try:
        aggregator = ReportDataAggregator(session_dir)
        data = await aggregator.aggregate()
        return data
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to aggregate session data: {e}",
        )
