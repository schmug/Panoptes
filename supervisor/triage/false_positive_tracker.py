#!/usr/bin/env python3
"""
False positive tracker for monitoring triage accuracy and rejection rates.

Tracks triage outcomes per session:
- Phase 1 rejections (initial review rejects)
- Phase 2 non-reproductions (validation failures)
- Phase 3 completions (valid findings)
- Overall false positive rate
"""

import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime, timezone
import aiofiles


class FalsePositiveTracker:
    """
    Session-specific tracker for triage false positive rates.

    Monitors triage outcomes and computes accuracy metrics to help
    identify patterns and improve triage quality over time.
    """

    def __init__(self, session_dir: Path):
        """
        Initialize false positive tracker for a specific session.

        Args:
            session_dir: Path to the supervisor session directory
        """
        self.storage_path = session_dir / "triage_stats.json"
        # Ensure the session directory exists
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize stats structure
        self.stats: Dict[str, Any] = {
            "total_triages": 0,
            "phase_1_rejections": 0,
            "phase_2_not_reproduced": 0,
            "phase_3_completions": 0,
            "false_positive_count": 0,
            "false_positive_rate": 0.0,
            "last_updated": None,
            "triage_history": [],  # List of individual triage outcomes
        }

        logging.info(f"📊 Initialized FalsePositiveTracker at {self.storage_path}")

    async def load_stats(self) -> Dict[str, Any]:
        """
        Load triage statistics from disk.

        Returns:
            Dictionary of triage statistics
        """
        if not self.storage_path.exists():
            logging.debug("📊 No existing triage stats found, using defaults")
            return self.stats.copy()

        try:
            async with aiofiles.open(self.storage_path, "r") as f:
                content = await f.read()
                loaded_stats = json.loads(content)
                logging.debug(
                    f"📊 Loaded triage stats: {loaded_stats['total_triages']} total, "
                    f"{loaded_stats['false_positive_rate']:.1%} FP rate"
                )
                return loaded_stats
        except Exception as e:
            logging.error(f"❌ Error loading triage stats: {e}")
            return self.stats.copy()

    async def save_stats(self, stats: Dict[str, Any]) -> None:
        """
        Save triage statistics to disk.

        Args:
            stats: Dictionary of triage statistics to save
        """
        try:
            # Update timestamp
            stats["last_updated"] = datetime.now(timezone.utc).isoformat()

            async with aiofiles.open(self.storage_path, "w") as f:
                await f.write(json.dumps(stats, indent=2))

            logging.debug(f"📊 Saved triage stats to {self.storage_path}")
        except Exception as e:
            logging.error(f"❌ Error saving triage stats: {e}")

    async def record_triage_outcome(
        self,
        triager_id: str,
        phase: int,
        outcome: str,
        confidence_score: Optional[float] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Record a triage outcome and update statistics.

        Args:
            triager_id: Unique ID of the triager instance
            phase: Triage phase (1, 2, or 3)
            outcome: Phase outcome ("REJECT", "NOT_REPRODUCED", "COMPLETED")
            confidence_score: Optional AI confidence score (0.0-1.0)
            notes: Optional notes about the triage outcome

        Returns:
            Updated statistics dictionary
        """
        # Load current stats
        stats = await self.load_stats()

        # Record the triage outcome
        triage_entry = {
            "triager_id": triager_id,
            "phase": phase,
            "outcome": outcome,
            "confidence_score": confidence_score,
            "notes": notes,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        # Increment total triages (only on first record for this triager)
        existing_entries = [
            entry
            for entry in stats["triage_history"]
            if entry.get("triager_id") == triager_id
        ]

        if not existing_entries:
            stats["total_triages"] += 1

        # Update phase-specific counters
        if phase == 1 and outcome == "REJECT":
            stats["phase_1_rejections"] += 1
            stats["false_positive_count"] += 1
            conf_str = (
                f"{confidence_score:.2f}" if confidence_score is not None else "N/A"
            )
            logging.info(
                f"📊 Phase 1 rejection recorded for {triager_id} "
                f"(confidence: {conf_str})"
            )
        elif phase == 2 and outcome == "NOT_REPRODUCED":
            stats["phase_2_not_reproduced"] += 1
            stats["false_positive_count"] += 1
            conf_str = (
                f"{confidence_score:.2f}" if confidence_score is not None else "N/A"
            )
            logging.info(
                f"📊 Phase 2 non-reproduction recorded for {triager_id} "
                f"(confidence: {conf_str})"
            )
        elif phase == 3 and outcome == "COMPLETED":
            stats["phase_3_completions"] += 1
            logging.info(
                f"📊 Phase 3 completion recorded for {triager_id} (valid finding)"
            )

        # Calculate false positive rate
        if stats["total_triages"] > 0:
            stats["false_positive_rate"] = (
                stats["false_positive_count"] / stats["total_triages"]
            )
        else:
            stats["false_positive_rate"] = 0.0

        # Add to history
        stats["triage_history"].append(triage_entry)

        # Save updated stats
        await self.save_stats(stats)

        # Log summary
        logging.info(
            f"📊 Triage stats updated: "
            f"{stats['total_triages']} total, "
            f"{stats['false_positive_count']} FP, "
            f"{stats['false_positive_rate']:.1%} FP rate"
        )

        return stats

    async def get_stats(self) -> Dict[str, Any]:
        """
        Get current triage statistics.

        Returns:
            Dictionary containing:
                - total_triages: Total number of triages started
                - phase_1_rejections: Number of Phase 1 rejections
                - phase_2_not_reproduced: Number of Phase 2 non-reproductions
                - phase_3_completions: Number of valid findings
                - false_positive_count: Total false positives (P1 + P2)
                - false_positive_rate: FP rate as decimal (0.0-1.0)
                - last_updated: ISO timestamp of last update
                - triage_history: List of individual triage outcomes
        """
        return await self.load_stats()

    async def get_summary(self) -> str:
        """
        Get human-readable summary of triage statistics.

        Returns:
            Formatted string summarizing triage performance
        """
        stats = await self.get_stats()

        total = stats["total_triages"]
        if total == 0:
            return "📊 No triage attempts recorded yet"

        p1_rejections = stats["phase_1_rejections"]
        p2_not_reproduced = stats["phase_2_not_reproduced"]
        p3_completions = stats["phase_3_completions"]
        fp_count = stats["false_positive_count"]
        fp_rate = stats["false_positive_rate"]

        summary = f"""📊 Triage Performance Summary
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Total Triages:          {total}
Valid Findings:         {p3_completions} ({p3_completions / total:.1%})
False Positives:        {fp_count} ({fp_rate:.1%})
  - Phase 1 Rejections: {p1_rejections}
  - Phase 2 Not Repro:  {p2_not_reproduced}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"""

        return summary

    async def get_recent_triages(self, limit: int = 10) -> list:
        """
        Get most recent triage outcomes.

        Args:
            limit: Maximum number of entries to return

        Returns:
            List of recent triage entries (newest first)
        """
        stats = await self.load_stats()
        history = stats.get("triage_history", [])

        # Return most recent entries (reverse order)
        return list(reversed(history[-limit:]))

    async def clear_stats(self) -> None:
        """
        Clear all triage statistics (useful for testing or reset).

        This removes the stats file and resets internal state.
        """
        if self.storage_path.exists():
            self.storage_path.unlink()
            logging.info("📊 Cleared triage statistics")

        # Reset internal stats
        self.stats = {
            "total_triages": 0,
            "phase_1_rejections": 0,
            "phase_2_not_reproduced": 0,
            "phase_3_completions": 0,
            "false_positive_count": 0,
            "false_positive_rate": 0.0,
            "last_updated": None,
            "triage_history": [],
        }


# Session-level singleton management (similar to VulnerabilityStorage pattern)
_session_fp_trackers: Dict[str, FalsePositiveTracker] = {}


def get_session_fp_tracker(session_dir: Path) -> FalsePositiveTracker:
    """
    Get or create a FalsePositiveTracker for a specific session.

    Args:
        session_dir: Path to the supervisor session directory

    Returns:
        FalsePositiveTracker instance for the session
    """
    session_key = str(session_dir.resolve())

    if session_key not in _session_fp_trackers:
        _session_fp_trackers[session_key] = FalsePositiveTracker(session_dir)
        logging.debug(
            f"📊 Created new FalsePositiveTracker for session: {session_dir.name}"
        )

    return _session_fp_trackers[session_key]
