"""
Unit tests for the WorkingHoursManager class.

These tests verify the working hours logic including:
- Time checking within working hours
- Sleep duration calculations
- Timezone handling
"""
import pytest
from datetime import datetime
import pytz

from supervisor.working_hours import WorkingHoursManager


class TestWorkingHoursManager:
    """Tests for WorkingHoursManager initialization and basic functionality."""

    def test_default_initialization(self):
        """Test that default initialization uses expected values."""
        manager = WorkingHoursManager()
        assert manager.start_hour == 9
        assert manager.end_hour == 17
        assert manager.timezone_str == "US/Pacific"

    def test_custom_hours(self):
        """Test initialization with custom working hours."""
        manager = WorkingHoursManager(start_hour=8, end_hour=20)
        assert manager.start_hour == 8
        assert manager.end_hour == 20

    def test_custom_timezone(self):
        """Test initialization with different timezone."""
        manager = WorkingHoursManager(timezone_str="UTC")
        assert manager.timezone == pytz.UTC

    def test_invalid_timezone_falls_back_to_utc(self):
        """Test that invalid timezone falls back to UTC."""
        manager = WorkingHoursManager(timezone_str="Invalid/Timezone")
        assert manager.timezone == pytz.UTC


class TestIsWithinWorkingHours:
    """Tests for the is_within_working_hours method."""

    def test_time_during_working_hours(self):
        """Test that mid-day time is within working hours."""
        manager = WorkingHoursManager(start_hour=9, end_hour=17, timezone_str="UTC")
        # Create a datetime that's definitely within working hours (noon UTC on a weekday)
        test_time = datetime(2024, 1, 15, 12, 0, 0, tzinfo=pytz.UTC)  # Monday at noon
        assert manager.is_within_working_hours(test_time) is True

    def test_time_before_working_hours(self):
        """Test that early morning time is outside working hours."""
        manager = WorkingHoursManager(start_hour=9, end_hour=17, timezone_str="UTC")
        test_time = datetime(2024, 1, 15, 5, 0, 0, tzinfo=pytz.UTC)  # Monday at 5 AM
        assert manager.is_within_working_hours(test_time) is False

    def test_time_after_working_hours(self):
        """Test that evening time is outside working hours."""
        manager = WorkingHoursManager(start_hour=9, end_hour=17, timezone_str="UTC")
        test_time = datetime(2024, 1, 15, 20, 0, 0, tzinfo=pytz.UTC)  # Monday at 8 PM
        assert manager.is_within_working_hours(test_time) is False

    def test_boundary_at_start_hour(self):
        """Test that start hour is within working hours."""
        manager = WorkingHoursManager(start_hour=9, end_hour=17, timezone_str="UTC")
        # Exactly at 9:00 AM on Monday
        start_time = datetime(2024, 1, 15, 9, 0, 0, tzinfo=pytz.UTC)
        assert manager.is_within_working_hours(start_time) is True

    def test_boundary_at_end_hour(self):
        """Test that end hour boundary behavior."""
        manager = WorkingHoursManager(start_hour=9, end_hour=17, timezone_str="UTC")
        # Exactly at 5:00 PM on Monday
        end_time = datetime(2024, 1, 15, 17, 0, 0, tzinfo=pytz.UTC)
        # End hour is typically exclusive
        assert manager.is_within_working_hours(end_time) is False


class TestGetStatusInfo:
    """Tests for the get_status_info method."""

    def test_status_info_returns_dict(self):
        """Test that get_status_info returns a dictionary."""
        manager = WorkingHoursManager()
        status = manager.get_status_info()
        assert isinstance(status, dict)

    def test_status_info_has_required_keys(self):
        """Test that status info contains expected keys."""
        manager = WorkingHoursManager()
        status = manager.get_status_info()
        assert "in_working_hours" in status
        assert "current_time" in status
        assert "working_hours" in status
        assert "status" in status
