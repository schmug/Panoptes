"""
API tests for config endpoints.

These tests verify CRUD operations on configuration files.
"""

import yaml
from pathlib import Path


class TestListConfigs:
    """Tests for GET /configs endpoint."""

    def test_list_configs_returns_list(self, api_client):
        """Test that listing configs returns a list."""
        response = api_client.get("/configs")

        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_list_configs_contains_yaml_files(self, api_client):
        """Test that listed configs are YAML files."""
        response = api_client.get("/configs")

        assert response.status_code == 200
        configs = response.json()

        for config in configs:
            assert config.endswith(".yaml") or config.endswith(".yml")


class TestGetConfig:
    """Tests for GET /configs/{path} endpoint."""

    def test_get_existing_config(self, api_client):
        """Test getting an existing config file."""
        # First list configs to get a valid path
        list_response = api_client.get("/configs")
        configs = list_response.json()

        if configs:
            config_path = configs[0]
            response = api_client.get(f"/configs/{config_path}")

            assert response.status_code == 200
            assert isinstance(response.json(), dict)

    def test_get_nonexistent_config(self, api_client):
        """Test getting a nonexistent config returns 404."""
        response = api_client.get("/configs/nonexistent/config.yaml")

        assert response.status_code == 404


class TestCreateConfig:
    """Tests for POST /configs endpoint."""

    def test_create_config(self, api_client, tmp_path, monkeypatch):
        """Test creating a new config file."""
        # Change to temp directory to avoid polluting real configs
        test_config_path = tmp_path / "test_config.yaml"

        response = api_client.post(
            "/configs",
            json={
                "path": str(test_config_path),
                "content": {
                    "instructions": "Test config",
                    "submission_config": {"type": "ctf"},
                },
            },
        )

        assert response.status_code == 200
        assert response.json()["status"] == "created"

        # Verify file was created
        assert test_config_path.exists()

        # Clean up
        test_config_path.unlink()

    def test_create_config_adds_yaml_extension(self, api_client, tmp_path):
        """Test that .yaml extension is added if missing."""
        test_config_path = tmp_path / "test_no_ext"

        response = api_client.post(
            "/configs",
            json={
                "path": str(test_config_path),
                "content": {"instructions": "Test"},
            },
        )

        assert response.status_code == 200

        # Should have added .yaml extension
        yaml_path = Path(str(test_config_path) + ".yaml")
        assert yaml_path.exists()

        # Clean up
        yaml_path.unlink()

    def test_create_config_rejects_path_traversal(self, api_client):
        """Test that path traversal is rejected."""
        response = api_client.post(
            "/configs",
            json={
                "path": "../../../etc/passwd.yaml",
                "content": {"instructions": "Malicious"},
            },
        )

        assert response.status_code == 400
        assert "Invalid path" in response.json()["detail"]

    def test_create_duplicate_config_fails(self, api_client, tmp_path):
        """Test that creating duplicate config fails."""
        test_config_path = tmp_path / "duplicate.yaml"

        # Create first time
        api_client.post(
            "/configs",
            json={"path": str(test_config_path), "content": {"first": True}},
        )

        # Try to create again
        response = api_client.post(
            "/configs",
            json={"path": str(test_config_path), "content": {"second": True}},
        )

        assert response.status_code == 400
        assert "already exists" in response.json()["detail"]

        # Clean up
        test_config_path.unlink()


class TestUpdateConfig:
    """Tests for PUT /configs/{path} endpoint."""

    def test_update_existing_config(self, api_client, tmp_path):
        """Test updating an existing config."""
        test_config_path = tmp_path / "update_test.yaml"

        # Create initial config
        api_client.post(
            "/configs",
            json={"path": str(test_config_path), "content": {"version": 1}},
        )

        # Update it
        response = api_client.put(
            f"/configs/{test_config_path}",
            json={"path": str(test_config_path), "content": {"version": 2}},
        )

        assert response.status_code == 200
        assert response.json()["status"] == "updated"

        # Verify content was updated
        with open(test_config_path) as f:
            content = yaml.safe_load(f)
            assert content["version"] == 2

        # Clean up
        test_config_path.unlink()

    def test_update_nonexistent_config(self, api_client):
        """Test updating nonexistent config returns 404."""
        response = api_client.put(
            "/configs/nonexistent/config.yaml",
            json={"path": "nonexistent/config.yaml", "content": {"test": True}},
        )

        assert response.status_code == 404


class TestDeleteConfig:
    """Tests for DELETE /configs/{path} endpoint."""

    def test_delete_existing_config(self, api_client, tmp_path):
        """Test deleting an existing config."""
        test_config_path = tmp_path / "delete_test.yaml"

        # Create config
        api_client.post(
            "/configs",
            json={"path": str(test_config_path), "content": {"test": True}},
        )

        # Delete it
        response = api_client.delete(f"/configs/{test_config_path}")

        assert response.status_code == 200
        assert response.json()["status"] == "deleted"

        # Verify file was deleted
        assert not test_config_path.exists()

    def test_delete_nonexistent_config(self, api_client):
        """Test deleting nonexistent config returns 404."""
        response = api_client.delete("/configs/nonexistent/config.yaml")

        assert response.status_code == 404
