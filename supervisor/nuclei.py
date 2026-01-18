import asyncio
import json
import logging
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import aiofiles

logger = logging.getLogger(__name__)

DEFAULT_RATE_LIMIT_SECONDS = 60
DEFAULT_TIMEOUT_SECONDS = 900
DEFAULT_MAX_FINDINGS = 200


@dataclass
class NucleiScanSummary:
    total_raw: int
    total_filtered: int
    parse_errors: int
    truncated: bool
    by_severity: Dict[str, int]


def _normalize_list(value: Any) -> List[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if item]
    if isinstance(value, str):
        return [item for item in re.split(r"[,\s]+", value) if item]
    return [str(value)]


def normalize_severities(value: Any) -> List[str]:
    return [item.lower() for item in _normalize_list(value)]


def resolve_target(
    config: Dict[str, Any], override: Optional[str] = None
) -> Optional[str]:
    if override:
        return override

    for key in ("target", "scope", "url", "host"):
        candidate = config.get(key)
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()
        if isinstance(candidate, list) and candidate:
            if isinstance(candidate[0], str) and candidate[0].strip():
                return candidate[0].strip()

    targets = config.get("targets")
    if isinstance(targets, list) and targets:
        first = targets[0]
        if isinstance(first, str) and first.strip():
            return first.strip()
        if isinstance(first, dict):
            for key in ("url", "target", "scope", "host"):
                candidate = first.get(key)
                if isinstance(candidate, str) and candidate.strip():
                    return candidate.strip()

    return None


def resolve_templates(
    templates: Optional[List[str]],
    templates_dir: Optional[str],
) -> List[str]:
    resolved = []
    for template in _normalize_list(templates):
        if templates_dir and not Path(template).is_absolute():
            resolved.append(str(Path(templates_dir) / template))
        else:
            resolved.append(template)
    return resolved


def build_nuclei_command(
    target: str,
    templates: Optional[List[str]] = None,
    severity: Optional[List[str]] = None,
    nuclei_binary: str = "nuclei",
    output_path: Optional[Path] = None,
) -> List[str]:
    cmd = [nuclei_binary, "-u", target, "-json", "-silent"]
    if templates:
        cmd.extend(["-t", ",".join(templates)])
    if severity:
        cmd.extend(["-severity", ",".join(severity)])
    if output_path:
        cmd.extend(["-o", str(output_path)])
    return cmd


def _normalize_references(value: Any) -> List[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if item]
    return [str(value)]


def _normalize_tags(value: Any) -> List[str]:
    if not value:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if item]
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    return [str(value)]


def normalize_finding(raw: Dict[str, Any]) -> Dict[str, Any]:
    info = raw.get("info") or {}
    template_id = raw.get("templateID") or raw.get("template-id") or raw.get("id")
    template_path = raw.get("template-path") or raw.get("templatePath")
    severity = (info.get("severity") or "").lower()
    matched_at = (
        raw.get("matched-at")
        or raw.get("matched_at")
        or raw.get("url")
        or raw.get("host")
    )
    finding = {
        "template_id": template_id,
        "template_path": template_path,
        "severity": severity or None,
        "name": info.get("name"),
        "matched_at": matched_at,
        "description": info.get("description"),
        "reference": _normalize_references(info.get("reference")),
        "tags": _normalize_tags(info.get("tags")),
    }

    extracted_results = raw.get("extracted-results") or raw.get("extracted_results")
    if extracted_results:
        finding["extracted_results"] = extracted_results

    matcher_name = raw.get("matcher-name") or raw.get("matcher_name")
    if matcher_name:
        finding["matcher"] = matcher_name

    return finding


def build_nuclei_context_payload(result: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "nuclei_findings": result.get("findings", []),
        "nuclei_summary": result.get("summary", {}),
        "nuclei_metadata": result.get("metadata", {}),
    }


def _compile_exclude_patterns(patterns: Optional[List[str]]) -> List["re.Pattern[str]"]:
    compiled = []
    for pattern in _normalize_list(patterns):
        try:
            compiled.append(re.compile(pattern))
        except re.error:
            compiled.append(re.compile(re.escape(pattern)))
    return compiled


def _matches_excludes(
    finding: Dict[str, Any], exclude_patterns: List["re.Pattern[str]"]
) -> bool:
    if not exclude_patterns:
        return False

    haystacks = [
        finding.get("template_id"),
        finding.get("template_path"),
        finding.get("name"),
        finding.get("matched_at"),
    ]
    tags = finding.get("tags")
    if tags:
        haystacks.append(",".join(tags))

    for pattern in exclude_patterns:
        for haystack in haystacks:
            if haystack and pattern.search(haystack):
                return True
    return False


async def _parse_nuclei_lines(
    lines: Iterable[str],
    severity_allowlist: Optional[List[str]],
    exclude_patterns: Optional[List[str]],
    max_findings: Optional[int],
) -> Tuple[List[Dict[str, Any]], NucleiScanSummary]:
    findings: List[Dict[str, Any]] = []
    total_raw = 0
    total_filtered = 0
    parse_errors = 0
    truncated = False
    severity_counts: Dict[str, int] = {}
    compiled_excludes = _compile_exclude_patterns(exclude_patterns)

    logger.debug(
        "[nuclei] Parsing lines with filters: severity_allowlist=%s, "
        "exclude_patterns=%s, max_findings=%s",
        severity_allowlist,
        exclude_patterns,
        max_findings,
    )

    for line in lines:
        line = line.strip()
        if not line:
            continue

        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            parse_errors += 1
            continue

        total_raw += 1
        finding = normalize_finding(raw)
        severity = finding.get("severity")
        if severity_allowlist and severity not in severity_allowlist:
            continue
        if _matches_excludes(finding, compiled_excludes):
            continue

        total_filtered += 1
        if severity:
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        if max_findings is not None and len(findings) >= max_findings:
            truncated = True
            continue

        findings.append(finding)

    summary = NucleiScanSummary(
        total_raw=total_raw,
        total_filtered=total_filtered,
        parse_errors=parse_errors,
        truncated=truncated,
        by_severity=severity_counts,
    )

    logger.debug(
        "[nuclei] Parsing complete: total_raw=%d, total_filtered=%d, "
        "parse_errors=%d, truncated=%s, by_severity=%s",
        total_raw,
        total_filtered,
        parse_errors,
        truncated,
        severity_counts,
    )

    return findings, summary


async def parse_nuclei_output(
    output_path: Optional[Path],
    stdout_text: str,
    severity_allowlist: Optional[List[str]],
    exclude_patterns: Optional[List[str]],
    max_findings: Optional[int],
) -> Tuple[List[Dict[str, Any]], NucleiScanSummary]:
    if output_path and output_path.exists():
        logger.debug("[nuclei] Reading output from file: %s", output_path)
        async with aiofiles.open(output_path, "r") as handle:
            lines = [line async for line in handle]
        logger.debug("[nuclei] Read %d lines from output file", len(lines))
    else:
        lines = stdout_text.splitlines()
        logger.debug(
            "[nuclei] Reading from stdout: %d lines (output_path=%s, exists=%s)",
            len(lines),
            output_path,
            output_path.exists() if output_path else None,
        )

    return await _parse_nuclei_lines(
        lines,
        severity_allowlist=severity_allowlist,
        exclude_patterns=exclude_patterns,
        max_findings=max_findings,
    )


async def run_nuclei_scan(
    target: str,
    templates: Optional[List[str]] = None,
    severity: Optional[List[str]] = None,
    exclude_patterns: Optional[List[str]] = None,
    output_path: Optional[Path] = None,
    templates_dir: Optional[str] = None,
    nuclei_binary: Optional[str] = None,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    max_findings: Optional[int] = DEFAULT_MAX_FINDINGS,
) -> Dict[str, Any]:
    logger.info(
        "[nuclei] Starting scan: target=%s, templates=%s, severity=%s, "
        "timeout=%ds, max_findings=%s",
        target,
        templates,
        severity,
        timeout_seconds,
        max_findings,
    )

    nuclei_binary_resolved: str = nuclei_binary or os.getenv("NUCLEI_BINARY") or "nuclei"
    templates_dir_resolved = templates_dir or os.getenv("NUCLEI_TEMPLATES_DIR")
    resolved_templates = resolve_templates(templates, templates_dir_resolved)
    severity_allowlist = normalize_severities(severity)
    start_time = datetime.now(timezone.utc)

    logger.debug(
        "[nuclei] Resolved config: binary=%s, templates_dir=%s, "
        "resolved_templates=%s, severity_allowlist=%s",
        nuclei_binary_resolved,
        templates_dir_resolved,
        resolved_templates,
        severity_allowlist,
    )

    cmd = build_nuclei_command(
        target=target,
        templates=resolved_templates or None,
        severity=severity_allowlist or None,
        nuclei_binary=nuclei_binary_resolved,
        output_path=output_path,
    )

    logger.info("[nuclei] Executing command: %s", " ".join(cmd))
    try:
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError:
        logger.error(
            "[nuclei] Binary not found: %s. Ensure nuclei is installed and "
            "NUCLEI_BINARY environment variable is set correctly.",
            nuclei_binary,
        )
        return {
            "findings": [],
            "summary": {
                "total_raw": 0,
                "total_filtered": 0,
                "parse_errors": 0,
                "truncated": False,
                "by_severity": {},
            },
            "metadata": {
                "target": target,
                "templates": resolved_templates,
                "severity": severity_allowlist,
                "exclude": _normalize_list(exclude_patterns),
                "output_path": str(output_path) if output_path else None,
                "returncode": None,
                "duration_seconds": None,
                "error": f"Nuclei binary not found: {nuclei_binary}",
            },
        }

    try:
        stdout_bytes, stderr_bytes = await asyncio.wait_for(
            process.communicate(), timeout=timeout_seconds
        )
    except asyncio.TimeoutError:
        logger.warning(
            "[nuclei] Scan timed out after %d seconds for target: %s. "
            "Consider increasing timeout or reducing scan scope.",
            timeout_seconds,
            target,
        )
        process.kill()
        return {
            "findings": [],
            "summary": {
                "total_raw": 0,
                "total_filtered": 0,
                "parse_errors": 0,
                "truncated": False,
                "by_severity": {},
            },
            "metadata": {
                "target": target,
                "templates": resolved_templates,
                "severity": severity_allowlist,
                "exclude": _normalize_list(exclude_patterns),
                "output_path": str(output_path) if output_path else None,
                "returncode": None,
                "duration_seconds": None,
                "error": f"Scan timed out after {timeout_seconds} seconds",
            },
        }

    stdout_text = stdout_bytes.decode() if stdout_bytes else ""
    stderr_text = stderr_bytes.decode() if stderr_bytes else ""

    logger.debug(
        "[nuclei] Process completed: returncode=%d, stdout_bytes=%d, stderr_bytes=%d",
        process.returncode or 0,
        len(stdout_bytes) if stdout_bytes else 0,
        len(stderr_bytes) if stderr_bytes else 0,
    )

    if stderr_text.strip():
        logger.debug("[nuclei] stderr output: %s", stderr_text.strip()[:500])

    if process.returncode != 0:
        logger.warning(
            "[nuclei] Non-zero exit code %d. This may indicate scan issues.",
            process.returncode or 0,
        )

    findings, summary = await parse_nuclei_output(
        output_path=output_path,
        stdout_text=stdout_text,
        severity_allowlist=severity_allowlist or None,
        exclude_patterns=exclude_patterns,
        max_findings=max_findings,
    )

    duration = (datetime.now(timezone.utc) - start_time).total_seconds()

    logger.info(
        "[nuclei] Scan complete: target=%s, findings=%d, duration=%.2fs, "
        "by_severity=%s",
        target,
        len(findings),
        duration,
        summary.by_severity,
    )

    if not findings:
        logger.warning(
            "[nuclei] No findings returned. Check: 1) target is reachable, "
            "2) templates match target, 3) severity filters are not too restrictive. "
            "total_raw=%d, total_filtered=%d, parse_errors=%d",
            summary.total_raw,
            summary.total_filtered,
            summary.parse_errors,
        )

    return {
        "findings": findings,
        "summary": {
            "total_raw": summary.total_raw,
            "total_filtered": summary.total_filtered,
            "parse_errors": summary.parse_errors,
            "truncated": summary.truncated,
            "by_severity": summary.by_severity,
        },
        "metadata": {
            "target": target,
            "templates": resolved_templates,
            "severity": severity_allowlist,
            "exclude": _normalize_list(exclude_patterns),
            "output_path": str(output_path) if output_path else None,
            "returncode": process.returncode,
            "duration_seconds": duration,
            "stdout_bytes": len(stdout_bytes) if stdout_bytes else 0,
            "stderr": stderr_text.strip() or None,
        },
    }
