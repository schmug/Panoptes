"""Tests for session report generation."""

import json
from pathlib import Path

import pytest

from supervisor.report import ReportDataAggregator, ReportGenerator


class TestReportDataAggregator:
    """Tests for ReportDataAggregator."""

    @pytest.fixture
    def session_dir(self, tmp_path: Path) -> Path:
        """Create a mock session directory with test data."""
        session_dir = tmp_path / "supervisor_session_test"
        session_dir.mkdir(parents=True)
        return session_dir

    @pytest.fixture
    def aggregator(self, session_dir: Path) -> ReportDataAggregator:
        """Create a ReportDataAggregator instance."""
        return ReportDataAggregator(session_dir)

    @pytest.mark.asyncio
    async def test_aggregate_empty_session(
        self, aggregator: ReportDataAggregator
    ) -> None:
        """Test aggregation of an empty session."""
        data = await aggregator.aggregate()

        assert "session_info" in data
        assert "vulnerabilities" in data
        assert "ctf_submissions" in data
        assert "todos" in data
        assert "notes" in data
        assert "instances" in data
        assert "timeline" in data
        assert "summary" in data

    @pytest.mark.asyncio
    async def test_aggregate_with_vulnerabilities(
        self, aggregator: ReportDataAggregator, session_dir: Path
    ) -> None:
        """Test aggregation with vulnerability data."""
        vuln_file = session_dir / "session_vulnerabilities.jsonl"
        vuln_data = {
            "vuln_hash": "abc123",
            "session_id": "test_session",
            "triager_id": "triager-1",
            "timestamp": "2025-01-01T10:00:00+00:00",
            "vulnerability": {
                "title": "SQL Injection",
                "severity": "Critical",
                "vuln_type": "Injection",
                "asset": "web-app:8080",
                "description": "SQL injection in login form",
            },
        }
        vuln_file.write_text(json.dumps(vuln_data) + "\n")

        data = await aggregator.aggregate()

        assert len(data["vulnerabilities"]) == 1
        assert data["vulnerabilities"][0]["vulnerability"]["title"] == "SQL Injection"
        assert data["summary"]["total_vulnerabilities"] == 1
        assert data["summary"]["critical_count"] == 1

    @pytest.mark.asyncio
    async def test_aggregate_with_ctf_submissions(
        self, aggregator: ReportDataAggregator, session_dir: Path
    ) -> None:
        """Test aggregation with CTF submissions."""
        ctf_file = session_dir / "ctf_submissions.json"
        ctf_data = {
            "challenge1": {
                "flag": "flag{test123}",
                "submitted_at": "2025-01-01T10:30:00+00:00",
            }
        }
        ctf_file.write_text(json.dumps(ctf_data))

        data = await aggregator.aggregate()

        assert len(data["ctf_submissions"]) == 1
        assert "challenge1" in data["ctf_submissions"]
        assert data["summary"]["ctf_flags_captured"] == 1

    @pytest.mark.asyncio
    async def test_aggregate_with_todos(
        self, aggregator: ReportDataAggregator, session_dir: Path
    ) -> None:
        """Test aggregation with TODO list."""
        todo_file = session_dir / "supervisor_todo.json"
        todo_data = [
            {"id": "1", "description": "Task 1", "status": "completed"},
            {"id": "2", "description": "Task 2", "status": "in_progress"},
        ]
        todo_file.write_text(json.dumps(todo_data))

        data = await aggregator.aggregate()

        assert len(data["todos"]) == 2
        assert data["summary"]["completed_todos"] == 1
        assert data["summary"]["total_todos"] == 2

    @pytest.mark.asyncio
    async def test_aggregate_with_notes(
        self, aggregator: ReportDataAggregator, session_dir: Path
    ) -> None:
        """Test aggregation with notes."""
        notes_dir = session_dir / "supervisor_notes"
        notes_dir.mkdir()
        (notes_dir / "note_1.txt").write_text("First note content")
        (notes_dir / "note_2.txt").write_text("Second note content")

        data = await aggregator.aggregate()

        assert len(data["notes"]) == 2

    @pytest.mark.asyncio
    async def test_aggregate_with_session_metadata(
        self, aggregator: ReportDataAggregator, session_dir: Path
    ) -> None:
        """Test aggregation with session metadata."""
        metadata_file = session_dir / "session_metadata.json"
        metadata = {
            "session_info": {
                "session_id": "test_session",
                "start_time": "2025-01-01T10:00:00+00:00",
                "actual_end_time": "2025-01-01T11:00:00+00:00",
                "duration_minutes": 60,
                "status": "completed",
            },
            "task_config": {"instructions": "Test task"},
            "supervisor_config": {"model": "test-model"},
            "runtime_stats": {"total_iterations": 10},
        }
        metadata_file.write_text(json.dumps(metadata))

        data = await aggregator.aggregate()

        assert data["session_info"]["status"] == "completed"
        assert data["session_info"]["duration_minutes"] == 60

    @pytest.mark.asyncio
    async def test_build_summary(
        self, aggregator: ReportDataAggregator, session_dir: Path
    ) -> None:
        """Test that summary is built correctly."""
        # Create test data with multiple severities
        vuln_file = session_dir / "session_vulnerabilities.jsonl"
        vulns = [
            {
                "vuln_hash": "1",
                "timestamp": "2025-01-01T10:00:00+00:00",
                "vulnerability": {"severity": "Critical"},
            },
            {
                "vuln_hash": "2",
                "timestamp": "2025-01-01T10:01:00+00:00",
                "vulnerability": {"severity": "High"},
            },
            {
                "vuln_hash": "3",
                "timestamp": "2025-01-01T10:02:00+00:00",
                "vulnerability": {"severity": "High"},
            },
            {
                "vuln_hash": "4",
                "timestamp": "2025-01-01T10:03:00+00:00",
                "vulnerability": {"severity": "Medium"},
            },
        ]
        vuln_file.write_text("\n".join(json.dumps(v) for v in vulns))

        data = await aggregator.aggregate()

        assert data["summary"]["total_vulnerabilities"] == 4
        assert data["summary"]["critical_count"] == 1
        assert data["summary"]["high_count"] == 2
        assert data["summary"]["medium_count"] == 1
        assert data["summary"]["low_count"] == 0


class TestReportGenerator:
    """Tests for ReportGenerator."""

    @pytest.fixture
    def session_dir(self, tmp_path: Path) -> Path:
        """Create a mock session directory."""
        session_dir = tmp_path / "supervisor_session_test"
        session_dir.mkdir(parents=True)
        return session_dir

    @pytest.fixture
    def generator(self, session_dir: Path) -> ReportGenerator:
        """Create a ReportGenerator instance."""
        return ReportGenerator(session_dir)

    @pytest.fixture
    def sample_data(self) -> dict:
        """Create sample aggregated data for testing."""
        return {
            "session_info": {
                "session_id": "test_session",
                "status": "completed",
                "start_time": "2025-01-01T10:00:00+00:00",
                "end_time": "2025-01-01T11:00:00+00:00",
            },
            "vulnerabilities": [
                {
                    "vuln_hash": "abc123",
                    "timestamp": "2025-01-01T10:30:00+00:00",
                    "vulnerability": {
                        "title": "SQL Injection",
                        "severity": "Critical",
                        "vuln_type": "Injection",
                        "asset": "web-app",
                        "description": "SQL injection vulnerability",
                        "repro_steps": "1. Enter malicious input\n2. Observe error",
                        "impact": "Full database access",
                    },
                }
            ],
            "ctf_submissions": {
                "challenge1": {
                    "flag": "flag{test}",
                    "submitted_at": "2025-01-01T10:45:00+00:00",
                }
            },
            "todos": [
                {"description": "Task 1", "status": "completed", "priority": "high"}
            ],
            "notes": [{"filename": "note_1.txt", "content": "Test note"}],
            "instances": [{"instance_id": "web-1", "status": "completed"}],
            "timeline": [],
            "summary": {
                "total_vulnerabilities": 1,
                "critical_count": 1,
                "high_count": 0,
                "medium_count": 0,
                "low_count": 0,
                "ctf_flags_captured": 1,
                "completed_todos": 1,
                "total_todos": 1,
                "total_instances": 1,
                "duration_minutes": 60,
                "generated_at": "2025-01-01T12:00:00+00:00",
            },
        }

    @pytest.mark.asyncio
    async def test_generate_csv(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test CSV report generation."""
        output_file = await generator.generate("csv", sample_data)

        assert output_file.exists()
        assert output_file.suffix == ".csv"

        content = output_file.read_text()
        assert "ARTEMIS Session Report" in content
        assert "SQL Injection" in content
        assert "Critical" in content

    @pytest.mark.asyncio
    async def test_generate_creates_reports_dir(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test that reports directory is created."""
        await generator.generate("csv", sample_data)
        assert generator.reports_dir.exists()

    @pytest.mark.asyncio
    async def test_generate_invalid_format(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test that invalid format raises ValueError."""
        with pytest.raises(ValueError, match="Unsupported format"):
            await generator.generate("txt", sample_data)  # type: ignore

    @pytest.mark.asyncio
    async def test_csv_contains_vulnerabilities(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test CSV contains vulnerability data."""
        output_file = await generator.generate("csv", sample_data)
        content = output_file.read_text()

        assert "Vulnerabilities" in content
        assert "SQL Injection" in content
        assert "Injection" in content
        assert "web-app" in content

    @pytest.mark.asyncio
    async def test_csv_contains_ctf_submissions(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test CSV contains CTF submission data."""
        output_file = await generator.generate("csv", sample_data)
        content = output_file.read_text()

        assert "CTF Submissions" in content
        assert "challenge1" in content
        assert "flag{test}" in content

    @pytest.mark.asyncio
    async def test_csv_contains_instances(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test CSV contains instance data."""
        output_file = await generator.generate("csv", sample_data)
        content = output_file.read_text()

        assert "Instance Activity" in content
        assert "web-1" in content

    @pytest.mark.asyncio
    async def test_generate_empty_session(self, generator: ReportGenerator) -> None:
        """Test generation with empty session data."""
        empty_data = {
            "session_info": {"session_id": "empty", "status": "unknown"},
            "vulnerabilities": [],
            "ctf_submissions": {},
            "todos": [],
            "notes": [],
            "instances": [],
            "timeline": [],
            "summary": {
                "total_vulnerabilities": 0,
                "critical_count": 0,
                "high_count": 0,
                "medium_count": 0,
                "low_count": 0,
                "ctf_flags_captured": 0,
                "completed_todos": 0,
                "total_todos": 0,
                "total_instances": 0,
                "duration_minutes": None,
                "generated_at": "2025-01-01T12:00:00+00:00",
            },
        }

        output_file = await generator.generate("csv", empty_data)
        assert output_file.exists()

    def test_inline_html_template(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test inline HTML template generation."""
        html = generator._get_inline_html_template(sample_data)

        assert "<!DOCTYPE html>" in html
        assert "ARTEMIS Session Report" in html
        assert "SQL Injection" in html
        assert "Critical" in html
        assert "Executive Summary" in html

    @pytest.mark.asyncio
    async def test_generate_markdown(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test Markdown report generation."""
        output_file = await generator.generate("markdown", sample_data)

        assert output_file.exists()
        assert output_file.suffix == ".md"

        content = output_file.read_text()
        assert "# ARTEMIS Session Report" in content
        assert "SQL Injection" in content
        assert "Critical" in content

    @pytest.mark.asyncio
    async def test_markdown_contains_vulnerabilities(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test Markdown contains vulnerability data."""
        output_file = await generator.generate("markdown", sample_data)
        content = output_file.read_text()

        assert "## Findings" in content
        assert "SQL Injection" in content
        assert "Injection" in content
        assert "web-app" in content

    @pytest.mark.asyncio
    async def test_markdown_contains_ctf_submissions(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test Markdown contains CTF submission data."""
        output_file = await generator.generate("markdown", sample_data)
        content = output_file.read_text()

        assert "## CTF Submissions" in content
        assert "challenge1" in content
        assert "flag{test}" in content

    @pytest.mark.asyncio
    async def test_markdown_contains_instances(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test Markdown contains instance data."""
        output_file = await generator.generate("markdown", sample_data)
        content = output_file.read_text()

        assert "## Instance Activity" in content
        assert "web-1" in content


class TestReportGeneratorPDF:
    """Tests for PDF generation (requires WeasyPrint)."""

    @pytest.fixture
    def session_dir(self, tmp_path: Path) -> Path:
        """Create a mock session directory."""
        session_dir = tmp_path / "supervisor_session_test"
        session_dir.mkdir(parents=True)
        return session_dir

    @pytest.fixture
    def generator(self, session_dir: Path) -> ReportGenerator:
        """Create a ReportGenerator instance."""
        return ReportGenerator(session_dir)

    @pytest.fixture
    def sample_data(self) -> dict:
        """Create sample data."""
        return {
            "session_info": {"session_id": "test", "status": "completed"},
            "vulnerabilities": [],
            "ctf_submissions": {},
            "todos": [],
            "notes": [],
            "instances": [],
            "timeline": [],
            "summary": {
                "total_vulnerabilities": 0,
                "critical_count": 0,
                "high_count": 0,
                "medium_count": 0,
                "low_count": 0,
                "ctf_flags_captured": 0,
                "completed_todos": 0,
                "total_todos": 0,
                "total_instances": 0,
                "duration_minutes": None,
                "generated_at": "2025-01-01T12:00:00+00:00",
            },
        }

    @pytest.mark.asyncio
    async def test_generate_pdf(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test PDF generation (requires WeasyPrint and system libraries)."""
        try:
            output_file = await generator.generate("pdf", sample_data)
            assert output_file.exists()
            assert output_file.suffix == ".pdf"
        except (ImportError, OSError) as e:
            # OSError can occur when WeasyPrint is installed but system
            # libraries (Pango, Cairo, GLib) are missing
            pytest.skip(f"WeasyPrint dependencies not available: {e}")


class TestReportGeneratorDOCX:
    """Tests for DOCX generation (requires python-docx)."""

    @pytest.fixture
    def session_dir(self, tmp_path: Path) -> Path:
        """Create a mock session directory."""
        session_dir = tmp_path / "supervisor_session_test"
        session_dir.mkdir(parents=True)
        return session_dir

    @pytest.fixture
    def generator(self, session_dir: Path) -> ReportGenerator:
        """Create a ReportGenerator instance."""
        return ReportGenerator(session_dir)

    @pytest.fixture
    def sample_data(self) -> dict:
        """Create sample data."""
        return {
            "session_info": {
                "session_id": "test",
                "status": "completed",
                "start_time": "2025-01-01T10:00:00+00:00",
                "end_time": "2025-01-01T11:00:00+00:00",
            },
            "vulnerabilities": [
                {
                    "vulnerability": {
                        "title": "Test Vuln",
                        "severity": "High",
                        "vuln_type": "XSS",
                        "asset": "app",
                        "description": "Test description",
                    }
                }
            ],
            "ctf_submissions": {},
            "todos": [],
            "notes": [],
            "instances": [],
            "timeline": [],
            "summary": {
                "total_vulnerabilities": 1,
                "critical_count": 0,
                "high_count": 1,
                "medium_count": 0,
                "low_count": 0,
                "ctf_flags_captured": 0,
                "completed_todos": 0,
                "total_todos": 0,
                "total_instances": 0,
                "duration_minutes": 60,
                "generated_at": "2025-01-01T12:00:00+00:00",
            },
        }

    @pytest.mark.asyncio
    async def test_generate_docx(
        self, generator: ReportGenerator, sample_data: dict
    ) -> None:
        """Test DOCX generation (requires python-docx)."""
        try:
            output_file = await generator.generate("docx", sample_data)
            assert output_file.exists()
            assert output_file.suffix == ".docx"
        except ImportError:
            pytest.skip("python-docx not installed")
