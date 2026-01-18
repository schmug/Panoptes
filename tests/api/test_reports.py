"""Tests for report API endpoints."""

from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from supervisor.api.main import app


client = TestClient(app)


class TestGetReportEndpoint:
    """Tests for GET /sessions/{session_id}/report endpoint."""

    def test_get_report_session_not_found(self) -> None:
        """Test that 404 is returned for non-existent session."""
        response = client.get("/sessions/nonexistent/report?format=csv")
        assert response.status_code == 404
        assert "Session not found" in response.json()["detail"]

    def test_get_report_invalid_format(self, tmp_path: Path) -> None:
        """Test that invalid format parameter is rejected."""
        # FastAPI validates the Literal type automatically
        response = client.get("/sessions/test/report?format=txt")
        assert response.status_code == 422  # Validation error

    @patch("supervisor.api.routers.reports._get_session_dir")
    @patch("supervisor.api.routers.reports.ReportGenerator")
    def test_get_report_csv(
        self,
        mock_generator_class: AsyncMock,
        mock_get_session_dir: AsyncMock,
        tmp_path: Path,
    ) -> None:
        """Test CSV report generation and download."""
        # Setup mock session directory
        session_dir = tmp_path / "supervisor_test"
        session_dir.mkdir(parents=True)
        reports_dir = session_dir / "reports"
        reports_dir.mkdir()
        report_file = reports_dir / "session_report.csv"
        report_file.write_text("test,csv,data")

        mock_get_session_dir.return_value = session_dir

        response = client.get("/sessions/test/report?format=csv")
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"

    @patch("supervisor.api.routers.reports._get_session_dir")
    @patch("supervisor.api.routers.reports.ReportGenerator")
    def test_get_report_generates_if_not_exists(
        self,
        mock_generator_class: AsyncMock,
        mock_get_session_dir: AsyncMock,
        tmp_path: Path,
    ) -> None:
        """Test that report is generated if it doesn't exist."""
        session_dir = tmp_path / "supervisor_test"
        session_dir.mkdir(parents=True)
        reports_dir = session_dir / "reports"
        reports_dir.mkdir()

        mock_get_session_dir.return_value = session_dir

        # Setup mock generator
        mock_generator = AsyncMock()
        report_file = reports_dir / "session_report.csv"
        report_file.write_text("generated,csv,data")
        mock_generator.generate = AsyncMock(return_value=report_file)
        mock_generator_class.return_value = mock_generator

        response = client.get("/sessions/test/report?format=csv")
        # Note: The actual generation is async, so this test verifies the flow
        assert response.status_code == 200


class TestGenerateReportEndpoint:
    """Tests for POST /sessions/{session_id}/report/generate endpoint."""

    def test_generate_report_session_not_found(self) -> None:
        """Test that 404 is returned for non-existent session."""
        response = client.post("/sessions/nonexistent/report/generate")
        assert response.status_code == 404

    @patch("supervisor.api.routers.reports._get_session_dir")
    @patch("supervisor.api.routers.reports.ReportGenerator")
    @patch("supervisor.api.routers.reports.ReportDataAggregator")
    def test_generate_report_success(
        self,
        mock_aggregator_class: AsyncMock,
        mock_generator_class: AsyncMock,
        mock_get_session_dir: AsyncMock,
        tmp_path: Path,
    ) -> None:
        """Test successful report generation."""
        session_dir = tmp_path / "supervisor_test"
        session_dir.mkdir(parents=True)
        reports_dir = session_dir / "reports"
        reports_dir.mkdir()

        mock_get_session_dir.return_value = session_dir

        # Setup mock aggregator
        mock_aggregator = AsyncMock()
        mock_aggregator.aggregate = AsyncMock(
            return_value={"session_info": {"session_id": "test"}, "summary": {}}
        )
        mock_aggregator_class.return_value = mock_aggregator

        # Setup mock generator
        mock_generator = AsyncMock()
        report_file = reports_dir / "session_report.csv"
        report_file.write_text("test")
        mock_generator.generate = AsyncMock(return_value=report_file)
        mock_generator_class.return_value = mock_generator

        response = client.post("/sessions/test/report/generate?formats=csv")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"


class TestGetReportDataEndpoint:
    """Tests for GET /sessions/{session_id}/report/data endpoint."""

    def test_get_report_data_session_not_found(self) -> None:
        """Test that 404 is returned for non-existent session."""
        response = client.get("/sessions/nonexistent/report/data")
        assert response.status_code == 404

    @patch("supervisor.api.routers.reports._get_session_dir")
    @patch("supervisor.api.routers.reports.ReportDataAggregator")
    def test_get_report_data_success(
        self,
        mock_aggregator_class: AsyncMock,
        mock_get_session_dir: AsyncMock,
        tmp_path: Path,
    ) -> None:
        """Test successful report data retrieval."""
        session_dir = tmp_path / "supervisor_test"
        session_dir.mkdir(parents=True)

        mock_get_session_dir.return_value = session_dir

        # Setup mock aggregator
        mock_aggregator = AsyncMock()
        test_data = {
            "session_info": {"session_id": "test"},
            "vulnerabilities": [],
            "summary": {"total_vulnerabilities": 0},
        }
        mock_aggregator.aggregate = AsyncMock(return_value=test_data)
        mock_aggregator_class.return_value = mock_aggregator

        response = client.get("/sessions/test/report/data")
        assert response.status_code == 200
        data = response.json()
        assert "session_info" in data
        assert "vulnerabilities" in data
        assert "summary" in data
