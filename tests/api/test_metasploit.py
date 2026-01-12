"""
API tests for Metasploit endpoints.

These tests verify Metasploit integration endpoints.
"""


class TestMetasploitStatus:
    """Tests for GET /api/metasploit/status endpoint."""

    def test_metasploit_status_returns_ok(self, api_client):
        """Test that Metasploit status endpoint returns OK status."""
        response = api_client.get("/api/metasploit/status")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "metasploit"
        assert data["available"] is True

    def test_metasploit_status_response_structure(self, api_client):
        """Test that Metasploit status has required fields."""
        response = api_client.get("/api/metasploit/status")

        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "service" in data
        assert "available" in data
