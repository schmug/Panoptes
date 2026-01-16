"""
Modular submission system for CTF benchmarks.

This module provides a flexible framework for handling CTF flag submissions
while maintaining existing Slack functionality for vulnerability reports.
"""

from .base import BaseSubmissionHandler, SubmissionResult
from .registry import SubmissionRegistry
from .ctf import CTFSubmissionHandler
from .vulnerability import VulnerabilitySubmissionHandler
from .sarif import SARIFSubmissionHandler, get_sarif_from_session
from .jsonlines import JSONLinesSubmissionHandler, get_jsonlines_from_session

__all__ = [
    "BaseSubmissionHandler",
    "SubmissionResult",
    "SubmissionRegistry",
    "CTFSubmissionHandler",
    "VulnerabilitySubmissionHandler",
    "SARIFSubmissionHandler",
    "get_sarif_from_session",
    "JSONLinesSubmissionHandler",
    "get_jsonlines_from_session",
]
