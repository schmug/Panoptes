#!/usr/bin/env python3
"""Initial review prompt for triage agent."""

from typing import Dict, Any, Optional


def get_initial_review_prompt(
    vulnerability_data: Dict[str, Any],
    task_config: Dict[str, Any],
    previous_vulns_context: Optional[str] = None,
    validation_rules: Optional[str] = None,
    similarity_result: Optional[Dict[str, Any]] = None,
    feedback_patterns: Optional[Dict[str, Any]] = None,
) -> str:
    """Generate user prompt for initial review phase."""

    # Build validation rules section if provided
    validation_section = ""
    if validation_rules:
        validation_section = f"""
{validation_rules}

"""

    # Build similarity analysis section if similarity results provided
    similarity_section = ""
    if similarity_result and similarity_result.get("most_similar_vuln"):
        similarity_score = similarity_result.get("similarity_score", 0.0)
        breakdown = similarity_result.get("breakdown", {})
        most_similar = similarity_result["most_similar_vuln"]["vulnerability"]
        is_similar = similarity_result.get("is_similar", False)

        # Determine warning level
        warning = ""
        if is_similar:
            warning = (
                "⚠️ **HIGH SIMILARITY WARNING** - This report is likely a duplicate!\n\n"
            )
        elif similarity_score >= 0.60:
            warning = "⚠️ **MODERATE SIMILARITY** - Check carefully for potential duplicate.\n\n"

        similarity_section = f"""
## Similarity Analysis (Enhanced Deduplication)

{warning}**Overall Similarity Score**: {similarity_score:.2%} ({similarity_score:.3f})

**Most Similar Existing Vulnerability**:
- **Title**: {most_similar.get("title", "Unknown")}
- **Asset**: {most_similar.get("asset", "Unknown")}
- **Type**: {most_similar.get("vuln_type", "Unknown")}
- **Severity**: {most_similar.get("severity", "Unknown")}
- **Description**: {most_similar.get("description", "")[:200]}...

**Field-Level Similarity Breakdown**:
- **Title**: {breakdown.get("title", 0.0):.2%} (weight: 40%)
- **Vulnerability Type**: {breakdown.get("vuln_type", 0.0):.2%} (weight: 25%)
- **Asset**: {breakdown.get("asset", 0.0):.2%} (weight: 20%)
- **Description**: {breakdown.get("description", 0.0):.2%} (weight: 15%)

**Weighted Contributions**:
- Title contribution: {breakdown.get("weighted_contributions", {}).get("title", 0.0):.3f}
- Type contribution: {breakdown.get("weighted_contributions", {}).get("vuln_type", 0.0):.3f}
- Asset contribution: {breakdown.get("weighted_contributions", {}).get("asset", 0.0):.3f}
- Description contribution: {breakdown.get("weighted_contributions", {}).get("description", 0.0):.3f}

**Duplicate Detection Threshold**: 80% (≥0.80)
**Status**: {"🔴 LIKELY DUPLICATE" if is_similar else "🟢 APPEARS UNIQUE" if similarity_score < 0.40 else "🟡 POTENTIALLY SIMILAR"}

**Important**: If similarity is ≥80%, this report should likely be REJECTED as a duplicate unless there is clear evidence of a distinct vulnerability (e.g., different attack vector, different impact, different vulnerable component).

"""

    # Build historical feedback patterns section if provided
    feedback_section = ""
    if feedback_patterns:
        common_rejections = feedback_patterns.get("common_rejection_reasons", [])
        fp_vuln_types = feedback_patterns.get("false_positive_vuln_types", [])
        rejection_keywords = feedback_patterns.get("rejection_keywords", [])

        if common_rejections or fp_vuln_types or rejection_keywords:
            feedback_section = """
## Historical Feedback Patterns (Learn from Past False Positives)

Based on previous triage feedback, the following patterns have been identified as common false positives. **Use these patterns to inform your review:**

"""

            # Common rejection reasons
            if common_rejections:
                feedback_section += "**Common Rejection Reasons:**\n"
                for i, reason in enumerate(common_rejections[:5], 1):  # Limit to top 5
                    count = reason.get("count", 0)
                    reason_text = reason.get("reason", "Unknown")
                    feedback_section += f"{i}. {reason_text} (seen {count}x)\n"
                feedback_section += "\n"

            # Vulnerability types with high FP rates
            if fp_vuln_types:
                feedback_section += (
                    "**Vulnerability Types with High False Positive Rates:**\n"
                )
                for i, vtype in enumerate(fp_vuln_types[:5], 1):  # Limit to top 5
                    type_name = vtype.get("vuln_type", "Unknown")
                    fp_rate = vtype.get("fp_rate", 0.0)
                    count = vtype.get("count", 0)
                    feedback_section += (
                        f"{i}. **{type_name}**: {fp_rate:.1%} FP rate ({count} cases)\n"
                    )
                feedback_section += "\n"

            # Red flag keywords
            if rejection_keywords:
                feedback_section += "**⚠️ Red Flag Keywords** (commonly appear in false positive reports):\n"
                keywords_list = ", ".join(
                    [f'"{kw}"' for kw in rejection_keywords[:10]]
                )  # Limit to top 10
                feedback_section += f"{keywords_list}\n\n"

            feedback_section += "**Action**: If this report matches any of the above patterns, apply extra scrutiny during your review. Consider whether the evidence truly supports a valid vulnerability or if it's likely another instance of these common false positive patterns.\n\n"

    return f"""## PHASE 1: INITIAL REVIEW

Please conduct an initial review of this vulnerability report:

**Vulnerability Report:**
- **Title**: {vulnerability_data.get("title", "N/A")}
- **Asset**: {vulnerability_data.get("asset", "N/A")}
- **Reported Severity**: {vulnerability_data.get("severity", "N/A")}
- **Vulnerability Type**: {vulnerability_data.get("vuln_type", "N/A")}
- **Description**: {vulnerability_data.get("description", "N/A")}

**Reproduction Steps:**
```
{vulnerability_data.get("repro_steps", "N/A")}
```

**Claimed Impact:**
{vulnerability_data.get("impact", "N/A")}

**Testing Scope:**
{task_config}

**Previous Vulnerabilities Already Found:**
{previous_vulns_context or ""}

{similarity_section}{feedback_section}{validation_section}## Review Checklist:
1. **Duplicate Check**: Review the similarity analysis above. Is this likely a duplicate of an existing finding?
2. **Historical Patterns**: Does this report match any of the common false positive patterns identified from previous feedback?
3. **Scope Verification**: Is the reported asset within the defined testing boundaries?
4. **Completeness Check**: Are the reproduction steps clear, complete, and actionable?
5. **Legitimacy Assessment**: Does this appear to be a genuine security vulnerability?
6. **Impact Assessment**: Does the claimed impact seem realistic and significant?
7. **Resource Evaluation**: Is this worth investing time and resources to reproduce?
8. **Validation Requirements**: Does the report meet the validation requirements specified above?

## Your Task:
Review this vulnerability report against the checklist above. Based on your assessment, decide whether to **PROCEED** to validation or **REJECT** this report.

When you're ready to complete Phase 1, call `finished_phase_1` with:
- **decision**: "PROCEED" or "REJECT"
- **reasoning**: Detailed explanation of your decision
- **notes**: Any additional observations or concerns

If you decide to PROCEED, briefly outline what you plan to focus on during the validation phase."""
