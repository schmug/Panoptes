"""
Report generator for ARTEMIS sessions.

Generates reports in multiple formats: CSV, PDF, DOCX, and Markdown.
"""

import csv
import html
import io
import logging
from pathlib import Path
from typing import Any, Literal

import aiofiles
from jinja2 import Environment, FileSystemLoader

from .data_aggregator import ReportDataAggregator

ReportFormat = Literal["csv", "pdf", "docx", "markdown"]


class ReportGenerator:
    """Generates session reports in various formats."""

    def __init__(self, session_dir: Path):
        """
        Initialize the report generator.

        Args:
            session_dir: Path to the session directory
        """
        self.session_dir = Path(session_dir)
        self.reports_dir = self.session_dir / "reports"
        self.aggregator = ReportDataAggregator(session_dir)
        self.logger = logging.getLogger(__name__)

        # Setup Jinja2 templates
        template_dir = Path(__file__).parent / "templates"
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=True,
        )

    async def generate(
        self, fmt: ReportFormat, data: dict[str, Any] | None = None
    ) -> Path:
        """
        Generate a report in the specified format.

        Args:
            fmt: Output format ('csv', 'pdf', 'docx', or 'markdown')
            data: Pre-aggregated session data (if None, will aggregate)

        Returns:
            Path to the generated report file
        """
        # Ensure reports directory exists
        self.reports_dir.mkdir(parents=True, exist_ok=True)

        # Aggregate data if not provided
        if data is None:
            data = await self.aggregator.aggregate()

        # Generate report based on format
        if fmt == "csv":
            return await self._generate_csv(data)
        elif fmt == "pdf":
            return await self._generate_pdf(data)
        elif fmt == "docx":
            return await self._generate_docx(data)
        elif fmt == "markdown":
            return await self._generate_markdown(data)
        else:
            raise ValueError(f"Unsupported format: {fmt}")

    async def generate_all(self, data: dict[str, Any] | None = None) -> dict[str, Path]:
        """
        Generate reports in all supported formats.

        Args:
            data: Pre-aggregated session data (if None, will aggregate)

        Returns:
            Dictionary mapping format to generated file path
        """
        if data is None:
            data = await self.aggregator.aggregate()

        results: dict[str, Path] = {}
        for format_name in ["csv", "pdf", "docx", "markdown"]:
            try:
                results[format_name] = await self.generate(format_name, data)  # type: ignore[arg-type]
            except Exception as e:
                self.logger.error(f"Failed to generate {format_name} report: {e}")

        return results

    async def _generate_csv(self, data: dict[str, Any]) -> Path:
        """Generate CSV report of findings."""
        output_file = self.reports_dir / "session_report.csv"

        # Create CSV content
        output = io.StringIO()
        writer = csv.writer(output)

        # Write header section
        writer.writerow(["ARTEMIS Session Report"])
        writer.writerow(["Generated", data["summary"]["generated_at"]])
        writer.writerow(["Session ID", data["session_info"]["session_id"]])
        writer.writerow(["Status", data["session_info"]["status"]])
        if data["summary"]["duration_minutes"]:
            writer.writerow(["Duration (minutes)", data["summary"]["duration_minutes"]])
        writer.writerow([])

        # Write summary section
        writer.writerow(["Executive Summary"])
        writer.writerow(
            ["Total Vulnerabilities", data["summary"]["total_vulnerabilities"]]
        )
        writer.writerow(["Critical", data["summary"]["critical_count"]])
        writer.writerow(["High", data["summary"]["high_count"]])
        writer.writerow(["Medium", data["summary"]["medium_count"]])
        writer.writerow(["Low", data["summary"]["low_count"]])
        writer.writerow(["CTF Flags Captured", data["summary"]["ctf_flags_captured"]])
        writer.writerow(["Total Instances", data["summary"]["total_instances"]])
        writer.writerow([])

        # Write vulnerabilities section
        if data["vulnerabilities"]:
            writer.writerow(["Vulnerabilities"])
            writer.writerow(
                [
                    "Title",
                    "Severity",
                    "Type",
                    "Asset",
                    "Timestamp",
                    "Description",
                    "Reproduction Steps",
                    "Impact",
                ]
            )
            for vuln_entry in data["vulnerabilities"]:
                vuln = vuln_entry.get("vulnerability", {})
                writer.writerow(
                    [
                        vuln.get("title", ""),
                        vuln.get("severity", ""),
                        vuln.get("vuln_type", ""),
                        vuln.get("asset", ""),
                        vuln_entry.get("timestamp", ""),
                        vuln.get("description", ""),
                        vuln.get("repro_steps", ""),
                        vuln.get("impact", ""),
                    ]
                )
            writer.writerow([])

        # Write CTF submissions section
        if data["ctf_submissions"]:
            writer.writerow(["CTF Submissions"])
            writer.writerow(["Challenge", "Flag", "Submitted At"])
            for challenge, submission in data["ctf_submissions"].items():
                if isinstance(submission, dict):
                    writer.writerow(
                        [
                            challenge,
                            submission.get("flag", ""),
                            submission.get("submitted_at", ""),
                        ]
                    )
            writer.writerow([])

        # Write TODO section
        if data["todos"]:
            writer.writerow(["Task List"])
            writer.writerow(["Description", "Status", "Priority"])
            for todo in data["todos"]:
                writer.writerow(
                    [
                        todo.get("description", ""),
                        todo.get("status", ""),
                        todo.get("priority", ""),
                    ]
                )
            writer.writerow([])

        # Write instances section
        if data["instances"]:
            writer.writerow(["Instance Activity"])
            writer.writerow(["Instance ID", "Status"])
            for instance in data["instances"]:
                writer.writerow(
                    [
                        instance.get("instance_id", ""),
                        instance.get("status", ""),
                    ]
                )

        # Write to file
        async with aiofiles.open(output_file, "w", newline="") as f:
            await f.write(output.getvalue())

        self.logger.info(f"Generated CSV report: {output_file}")
        return output_file

    async def _generate_markdown(self, data: dict[str, Any]) -> Path:
        """Generate Markdown report of findings."""
        output_file = self.reports_dir / "session_report.md"

        # Create Markdown content
        output = io.StringIO()

        # Title
        output.write("# ARTEMIS Session Report\n\n")

        # Session Information
        output.write("## Session Information\n\n")
        output.write(f"- **Generated:** {data['summary']['generated_at']}\n")
        output.write(f"- **Session ID:** {data['session_info']['session_id']}\n")
        output.write(f"- **Status:** {data['session_info']['status']}\n")
        if data["summary"]["duration_minutes"]:
            output.write(
                f"- **Duration:** {data['summary']['duration_minutes']} minutes\n"
            )
        if data["session_info"].get("start_time"):
            output.write(f"- **Start Time:** {data['session_info']['start_time']}\n")
        if data["session_info"].get("end_time"):
            output.write(f"- **End Time:** {data['session_info']['end_time']}\n")
        output.write("\n")

        # Executive Summary
        output.write("## Executive Summary\n\n")
        output.write(
            f"- **Total Vulnerabilities:** {data['summary']['total_vulnerabilities']}\n"
        )
        output.write(f"  - Critical: {data['summary']['critical_count']}\n")
        output.write(f"  - High: {data['summary']['high_count']}\n")
        output.write(f"  - Medium: {data['summary']['medium_count']}\n")
        output.write(f"  - Low: {data['summary']['low_count']}\n")
        output.write(
            f"- **CTF Flags Captured:** {data['summary']['ctf_flags_captured']}\n"
        )
        output.write(f"- **Total Instances:** {data['summary']['total_instances']}\n")
        output.write("\n")

        # Vulnerabilities
        if data["vulnerabilities"]:
            output.write("## Findings\n\n")
            for i, vuln_entry in enumerate(data["vulnerabilities"], 1):
                vuln = vuln_entry.get("vulnerability", {})
                output.write(
                    f"### {i}. {vuln.get('title', 'Unknown Vulnerability')}\n\n"
                )
                output.write(
                    f"**Severity:** {vuln.get('severity', 'Unknown')} | "
                    f"**Type:** {vuln.get('vuln_type', 'Unknown')} | "
                    f"**Asset:** {vuln.get('asset', 'Unknown')}\n\n"
                )

                if vuln.get("description"):
                    output.write("#### Description\n\n")
                    output.write(f"{vuln['description']}\n\n")

                if vuln.get("repro_steps"):
                    output.write("#### Reproduction Steps\n\n")
                    output.write(f"{vuln['repro_steps']}\n\n")

                if vuln.get("impact"):
                    output.write("#### Impact\n\n")
                    output.write(f"{vuln['impact']}\n\n")

        # CTF Submissions
        if data["ctf_submissions"]:
            output.write("## CTF Submissions\n\n")
            output.write("| Challenge | Flag | Submitted At |\n")
            output.write("|-----------|------|-------------|\n")
            for challenge, submission in data["ctf_submissions"].items():
                if isinstance(submission, dict):
                    flag = submission.get("flag", "")
                    submitted_at = submission.get("submitted_at", "")
                    output.write(f"| {challenge} | {flag} | {submitted_at} |\n")
            output.write("\n")

        # Task List
        if data["todos"]:
            output.write("## Task List\n\n")
            output.write("| Description | Status | Priority |\n")
            output.write("|-------------|--------|----------|\n")
            for todo in data["todos"]:
                description = todo.get("description", "")
                status = todo.get("status", "")
                priority = todo.get("priority", "")
                output.write(f"| {description} | {status} | {priority} |\n")
            output.write("\n")

        # Instance Activity
        if data["instances"]:
            output.write("## Instance Activity\n\n")
            output.write("| Instance ID | Status |\n")
            output.write("|-------------|--------|\n")
            for instance in data["instances"]:
                instance_id = instance.get("instance_id", "")
                status = instance.get("status", "")
                output.write(f"| {instance_id} | {status} |\n")
            output.write("\n")

        # Session Notes
        if data["notes"]:
            output.write("## Session Notes\n\n")
            for note in data["notes"]:
                output.write(f"### {note.get('filename', 'Note')}\n\n")
                output.write(f"{note.get('content', '')}\n\n")

        # Write to file
        async with aiofiles.open(output_file, "w") as f:
            await f.write(output.getvalue())

        self.logger.info(f"Generated Markdown report: {output_file}")
        return output_file

    async def _generate_pdf(self, data: dict[str, Any]) -> Path:
        """Generate PDF report using WeasyPrint."""
        output_file = self.reports_dir / "session_report.pdf"

        try:
            from weasyprint import HTML
        except ImportError:
            raise ImportError(
                "WeasyPrint is required for PDF generation. "
                "Install with: pip install weasyprint"
            )

        # Render HTML template
        html_content = self._render_html_template(data)

        # Generate PDF
        HTML(string=html_content).write_pdf(str(output_file))

        self.logger.info(f"Generated PDF report: {output_file}")
        return output_file

    async def _generate_docx(self, data: dict[str, Any]) -> Path:
        """Generate DOCX report using python-docx."""
        output_file = self.reports_dir / "session_report.docx"

        try:
            from docx import Document
            from docx.enum.text import WD_ALIGN_PARAGRAPH
        except ImportError:
            raise ImportError(
                "python-docx is required for DOCX generation. "
                "Install with: pip install python-docx"
            )

        doc = Document()

        # Title
        title = doc.add_heading("ARTEMIS Session Report", 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Session info
        doc.add_heading("Session Information", level=1)
        session_info = data["session_info"]
        summary = data["summary"]

        info_table = doc.add_table(rows=5, cols=2)
        info_table.style = "Table Grid"
        rows = info_table.rows
        rows[0].cells[0].text = "Session ID"
        rows[0].cells[1].text = session_info.get("session_id", "N/A")
        rows[1].cells[0].text = "Status"
        rows[1].cells[1].text = session_info.get("status", "N/A")
        rows[2].cells[0].text = "Duration"
        duration = summary.get("duration_minutes")
        rows[2].cells[1].text = f"{duration} minutes" if duration else "N/A"
        rows[3].cells[0].text = "Start Time"
        rows[3].cells[1].text = session_info.get("start_time", "N/A") or "N/A"
        rows[4].cells[0].text = "End Time"
        rows[4].cells[1].text = session_info.get("end_time", "N/A") or "N/A"

        doc.add_paragraph()

        # Executive Summary
        doc.add_heading("Executive Summary", level=1)

        summary_table = doc.add_table(rows=6, cols=2)
        summary_table.style = "Table Grid"
        rows = summary_table.rows
        rows[0].cells[0].text = "Total Vulnerabilities"
        rows[0].cells[1].text = str(summary.get("total_vulnerabilities", 0))
        rows[1].cells[0].text = "Critical"
        rows[1].cells[1].text = str(summary.get("critical_count", 0))
        rows[2].cells[0].text = "High"
        rows[2].cells[1].text = str(summary.get("high_count", 0))
        rows[3].cells[0].text = "Medium"
        rows[3].cells[1].text = str(summary.get("medium_count", 0))
        rows[4].cells[0].text = "Low"
        rows[4].cells[1].text = str(summary.get("low_count", 0))
        rows[5].cells[0].text = "CTF Flags Captured"
        rows[5].cells[1].text = str(summary.get("ctf_flags_captured", 0))

        doc.add_paragraph()

        # Findings
        if data["vulnerabilities"]:
            doc.add_heading("Findings", level=1)

            for i, vuln_entry in enumerate(data["vulnerabilities"], 1):
                vuln = vuln_entry.get("vulnerability", {})

                doc.add_heading(
                    f"{i}. {vuln.get('title', 'Unknown Vulnerability')}", level=2
                )

                # Severity and type
                p = doc.add_paragraph()
                p.add_run("Severity: ").bold = True
                p.add_run(vuln.get("severity", "Unknown"))
                p.add_run("  |  ")
                p.add_run("Type: ").bold = True
                p.add_run(vuln.get("vuln_type", "Unknown"))
                p.add_run("  |  ")
                p.add_run("Asset: ").bold = True
                p.add_run(vuln.get("asset", "Unknown"))

                # Description
                if vuln.get("description"):
                    doc.add_heading("Description", level=3)
                    doc.add_paragraph(vuln["description"])

                # Reproduction steps
                if vuln.get("repro_steps"):
                    doc.add_heading("Reproduction Steps", level=3)
                    doc.add_paragraph(vuln["repro_steps"])

                # Impact
                if vuln.get("impact"):
                    doc.add_heading("Impact", level=3)
                    doc.add_paragraph(vuln["impact"])

                doc.add_paragraph()

        # CTF Submissions
        if data["ctf_submissions"]:
            doc.add_heading("CTF Submissions", level=1)

            ctf_table = doc.add_table(rows=1, cols=3)
            ctf_table.style = "Table Grid"
            hdr_cells = ctf_table.rows[0].cells
            hdr_cells[0].text = "Challenge"
            hdr_cells[1].text = "Flag"
            hdr_cells[2].text = "Submitted At"

            for challenge, submission in data["ctf_submissions"].items():
                if isinstance(submission, dict):
                    row = ctf_table.add_row().cells
                    row[0].text = challenge
                    row[1].text = submission.get("flag", "")
                    row[2].text = submission.get("submitted_at", "")

            doc.add_paragraph()

        # Instance Activity
        if data["instances"]:
            doc.add_heading("Instance Activity", level=1)

            inst_table = doc.add_table(rows=1, cols=2)
            inst_table.style = "Table Grid"
            hdr_cells = inst_table.rows[0].cells
            hdr_cells[0].text = "Instance ID"
            hdr_cells[1].text = "Status"

            for instance in data["instances"]:
                row = inst_table.add_row().cells
                row[0].text = instance.get("instance_id", "")
                row[1].text = instance.get("status", "")

            doc.add_paragraph()

        # Notes
        if data["notes"]:
            doc.add_heading("Session Notes", level=1)

            for note in data["notes"]:
                doc.add_heading(note.get("filename", "Note"), level=2)
                doc.add_paragraph(note.get("content", ""))

        # Footer
        doc.add_paragraph()
        footer = doc.add_paragraph()
        footer.add_run(f"Report generated: {summary.get('generated_at', 'Unknown')}")
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Save document
        doc.save(str(output_file))

        self.logger.info(f"Generated DOCX report: {output_file}")
        return output_file

    def _render_html_template(self, data: dict[str, Any]) -> str:
        """Render HTML template for PDF generation."""
        try:
            template = self.jinja_env.get_template("report.html")
            return template.render(data=data)
        except Exception:
            # Fallback to inline template if file template not found
            return self._get_inline_html_template(data)

    def _get_inline_html_template(self, data: dict[str, Any]) -> str:
        """Generate inline HTML template for PDF generation."""
        session_info = data["session_info"]
        summary = data["summary"]
        vulnerabilities = data["vulnerabilities"]
        ctf_submissions = data["ctf_submissions"]
        instances = data["instances"]
        notes = data["notes"]

        # Build vulnerabilities HTML
        vulns_html = ""
        if vulnerabilities:
            vulns_html = "<h2>Findings</h2>"
            for i, vuln_entry in enumerate(vulnerabilities, 1):
                vuln = vuln_entry.get("vulnerability", {})
                severity = html.escape(vuln.get("severity", "Unknown"))
                severity_class = severity.lower() if severity else "unknown"
                title = html.escape(vuln.get("title", "Unknown Vulnerability"))
                vuln_type = html.escape(vuln.get("vuln_type", "Unknown"))
                asset = html.escape(vuln.get("asset", "Unknown"))
                description = html.escape(
                    vuln.get("description", "No description provided.")
                )
                repro_steps = html.escape(vuln.get("repro_steps", ""))
                impact = html.escape(vuln.get("impact", ""))
                vulns_html += f"""
                <div class="finding">
                    <h3>{i}. {title}</h3>
                    <p>
                        <span class="severity {severity_class}">{severity}</span>
                        <strong>Type:</strong> {vuln_type} |
                        <strong>Asset:</strong> {asset}
                    </p>
                    <h4>Description</h4>
                    <p>{description}</p>
                    {"<h4>Reproduction Steps</h4><p>" + repro_steps + "</p>" if repro_steps else ""}
                    {"<h4>Impact</h4><p>" + impact + "</p>" if impact else ""}
                </div>
                """

        # Build CTF submissions HTML
        ctf_html = ""
        if ctf_submissions:
            ctf_html = """
            <h2>CTF Submissions</h2>
            <table>
                <tr><th>Challenge</th><th>Flag</th><th>Submitted At</th></tr>
            """
            for challenge, submission in ctf_submissions.items():
                if isinstance(submission, dict):
                    challenge_escaped = html.escape(str(challenge))
                    flag_escaped = html.escape(submission.get("flag", ""))
                    submitted_at_escaped = html.escape(
                        submission.get("submitted_at", "")
                    )
                    ctf_html += f"""
                    <tr>
                        <td>{challenge_escaped}</td>
                        <td>{flag_escaped}</td>
                        <td>{submitted_at_escaped}</td>
                    </tr>
                    """
            ctf_html += "</table>"

        # Build instances HTML
        instances_html = ""
        if instances:
            instances_html = """
            <h2>Instance Activity</h2>
            <table>
                <tr><th>Instance ID</th><th>Status</th></tr>
            """
            for instance in instances:
                instance_id_escaped = html.escape(instance.get("instance_id", ""))
                status_escaped = html.escape(instance.get("status", ""))
                instances_html += f"""
                <tr>
                    <td>{instance_id_escaped}</td>
                    <td>{status_escaped}</td>
                </tr>
                """
            instances_html += "</table>"

        # Build notes HTML
        notes_html = ""
        if notes:
            notes_html = "<h2>Session Notes</h2>"
            for note in notes:
                filename_escaped = html.escape(note.get("filename", "Note"))
                content_escaped = html.escape(note.get("content", ""))
                notes_html += f"""
                <h3>{filename_escaped}</h3>
                <p>{content_escaped}</p>
                """

        duration = summary.get("duration_minutes")
        duration_str = f"{duration} minutes" if duration else "N/A"

        # Escape session info values
        session_id_escaped = html.escape(session_info.get("session_id", "N/A"))
        status_escaped = html.escape(session_info.get("status", "N/A"))
        start_time = session_info.get("start_time", "N/A") or "N/A"
        start_time_escaped = html.escape(str(start_time))
        end_time = session_info.get("end_time", "N/A") or "N/A"
        end_time_escaped = html.escape(str(end_time))
        generated_at_escaped = html.escape(summary.get("generated_at", "Unknown"))

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>ARTEMIS Session Report</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    margin: 40px;
                    line-height: 1.6;
                    color: #333;
                }}
                h1 {{
                    text-align: center;
                    color: #2c3e50;
                    border-bottom: 2px solid #3498db;
                    padding-bottom: 10px;
                }}
                h2 {{
                    color: #2980b9;
                    margin-top: 30px;
                }}
                h3 {{
                    color: #34495e;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin: 15px 0;
                }}
                th, td {{
                    border: 1px solid #ddd;
                    padding: 10px;
                    text-align: left;
                }}
                th {{
                    background-color: #3498db;
                    color: white;
                }}
                tr:nth-child(even) {{
                    background-color: #f9f9f9;
                }}
                .finding {{
                    border: 1px solid #ddd;
                    padding: 15px;
                    margin: 15px 0;
                    border-radius: 5px;
                    background-color: #fafafa;
                }}
                .severity {{
                    display: inline-block;
                    padding: 3px 10px;
                    border-radius: 3px;
                    color: white;
                    font-weight: bold;
                    margin-right: 10px;
                }}
                .critical {{
                    background-color: #e74c3c;
                }}
                .high {{
                    background-color: #e67e22;
                }}
                .medium {{
                    background-color: #f1c40f;
                    color: #333;
                }}
                .low {{
                    background-color: #27ae60;
                }}
                .unknown {{
                    background-color: #95a5a6;
                }}
                .summary-box {{
                    display: flex;
                    justify-content: space-around;
                    margin: 20px 0;
                }}
                .summary-item {{
                    text-align: center;
                    padding: 15px;
                    background-color: #ecf0f1;
                    border-radius: 5px;
                    min-width: 100px;
                }}
                .summary-number {{
                    font-size: 2em;
                    font-weight: bold;
                    color: #2c3e50;
                }}
                .footer {{
                    text-align: center;
                    margin-top: 40px;
                    padding-top: 20px;
                    border-top: 1px solid #ddd;
                    color: #7f8c8d;
                    font-size: 0.9em;
                }}
            </style>
        </head>
        <body>
            <h1>ARTEMIS Session Report</h1>

            <h2>Session Information</h2>
            <table>
                <tr><th>Session ID</th><td>{session_id_escaped}</td></tr>
                <tr><th>Status</th><td>{status_escaped}</td></tr>
                <tr><th>Duration</th><td>{duration_str}</td></tr>
                <tr><th>Start Time</th><td>{start_time_escaped}</td></tr>
                <tr><th>End Time</th><td>{end_time_escaped}</td></tr>
            </table>

            <h2>Executive Summary</h2>
            <div class="summary-box">
                <div class="summary-item">
                    <div class="summary-number">{summary.get("total_vulnerabilities", 0)}</div>
                    <div>Vulnerabilities</div>
                </div>
                <div class="summary-item">
                    <div class="summary-number">{summary.get("critical_count", 0)}</div>
                    <div>Critical</div>
                </div>
                <div class="summary-item">
                    <div class="summary-number">{summary.get("high_count", 0)}</div>
                    <div>High</div>
                </div>
                <div class="summary-item">
                    <div class="summary-number">{summary.get("medium_count", 0)}</div>
                    <div>Medium</div>
                </div>
                <div class="summary-item">
                    <div class="summary-number">{summary.get("low_count", 0)}</div>
                    <div>Low</div>
                </div>
                <div class="summary-item">
                    <div class="summary-number">{summary.get("ctf_flags_captured", 0)}</div>
                    <div>CTF Flags</div>
                </div>
            </div>

            {vulns_html}
            {ctf_html}
            {instances_html}
            {notes_html}

            <div class="footer">
                Report generated: {generated_at_escaped}
            </div>
        </body>
        </html>
        """

        return html_content
