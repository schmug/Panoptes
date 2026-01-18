# Triage Validation System

Panoptes includes a sophisticated 3-phase triage system with configurable validation rules, automated CVSS scoring, confidence tracking, deduplication, and a feedback loop for continuous improvement.

## Overview

The triage system validates vulnerability findings through three phases:

1. **Phase 1: Initial Review** - Quick validation against rules and historical findings
2. **Phase 2: Reproduction Attempt** - Verify exploitability with evidence
3. **Phase 3: Severity Assessment** - Calculate CVSS score and confidence level

Each phase includes:
- **Validation Rules** - Per-vulnerability-type requirements
- **Confidence Scoring** - AI certainty tracking (0.0-1.0)
- **Auto-Deduplication** - Similarity detection against historical findings
- **False Positive Tracking** - Session-level FP rate monitoring
- **Feedback Loop** - User feedback improves future accuracy

---

## Configurable Validation Rules

### Overview

Validation rules define per-vulnerability-type requirements for triage. Rules are stored as YAML files in `configs/triage_rules/`.

### Rule Structure

```yaml
vuln_type: sql_injection
required_evidence:
  - HTTP request/response showing the injection
  - Database error message or query result
  - Proof of concept query demonstrating access
forbidden_patterns:
  - Generic SQL error without injection proof
  - WAF detection without bypass
minimum_severity: medium
require_reproduction: true
auto_reject_conditions:
  - No SQL query injection demonstrated
  - Cannot retrieve data from database
custom_checks:
  verify_data_exfiltration: true
```

### Rule Fields

| Field | Type | Description |
|-------|------|-------------|
| `vuln_type` | string | Vulnerability type identifier (e.g., `sql_injection`, `xss`) |
| `required_evidence` | list | Evidence items required for validation |
| `forbidden_patterns` | list | Patterns that trigger auto-rejection |
| `minimum_severity` | string | Minimum severity level (`low`, `medium`, `high`, `critical`) |
| `require_reproduction` | boolean | Whether Phase 2 reproduction is required |
| `auto_reject_conditions` | list | Conditions that automatically reject findings |
| `custom_checks` | dict | Additional checks specific to vulnerability type |

### Default Rule

The `default.yaml` rule applies to vulnerability types without specific rules:

```yaml
vuln_type: default
required_evidence:
  - HTTP request/response showing the vulnerability
  - Clear description of the security impact
  - Proof of concept demonstrating exploitability
  - Steps to reproduce the issue
forbidden_patterns:
  - Unsupported claim without evidence
  - Theoretical vulnerability without proof
  - Feature working as intended
  - No security impact demonstrated
minimum_severity: low
require_reproduction: true
auto_reject_conditions:
  - No reproduction steps provided
  - No evidence of actual vulnerability
  - Information disclosure with no security impact
  - Out of scope per engagement rules
  - Requires physical access without realistic scenario
  - Self-inflicted vulnerability (e.g., user compromises own account)
custom_checks:
  verify_security_impact: true
  check_scope: true
```

### Creating Custom Rules

1. Create a new YAML file in `configs/triage_rules/`:

```bash
# Create rule for XSS
cat > configs/triage_rules/xss.yaml << 'EOF'
vuln_type: xss
required_evidence:
  - HTTP request with payload
  - JavaScript execution proof (alert, console output)
  - Context of injection (stored vs reflected)
forbidden_patterns:
  - Self-XSS without realistic scenario
  - WAF blocked without bypass
minimum_severity: medium
require_reproduction: true
auto_reject_conditions:
  - No JavaScript execution demonstrated
  - Requires user to compromise themselves
custom_checks:
  verify_execution_context: true
  check_user_interaction: true
EOF
```

2. Reload rules via API:

```bash
curl -X POST http://localhost:8000/triage/rules/reload
```

### Managing Rules via API

**List all rules:**
```bash
curl http://localhost:8000/triage/rules
```

**Get specific rule:**
```bash
curl http://localhost:8000/triage/rules/sql_injection
```

**Create rule:**
```bash
curl -X POST http://localhost:8000/triage/rules \
  -H "Content-Type: application/json" \
  -d '{
    "vuln_type": "command_injection",
    "required_evidence": ["Command execution proof"],
    "minimum_severity": "high"
  }'
```

**Update rule:**
```bash
curl -X PUT http://localhost:8000/triage/rules/sql_injection \
  -H "Content-Type: application/json" \
  -d '{
    "minimum_severity": "high",
    "require_reproduction": true
  }'
```

**Delete rule (cannot delete 'default'):**
```bash
curl -X DELETE http://localhost:8000/triage/rules/command_injection
```

### Rule Validation in Phase 1

During Phase 1, the triage system:
1. Loads the rule for the vulnerability type (or falls back to `default`)
2. Checks for required evidence in the finding description
3. Scans for forbidden patterns that indicate false positives
4. Validates minimum severity threshold
5. Checks auto-reject conditions
6. Applies custom checks specific to the vulnerability type

Findings that fail validation are **rejected in Phase 1** without proceeding to reproduction.

---

## CVSS v3.1 Score Calculation

### Overview

Panoptes automatically calculates CVSS v3.1 Base Scores during Phase 3 (Severity Assessment).

### CVSS Metrics

The calculator implements all 8 CVSS v3.1 base metrics:

| Metric | Values | Description |
|--------|--------|-------------|
| **AV** - Attack Vector | N, A, L, P | Network, Adjacent, Local, Physical |
| **AC** - Attack Complexity | L, H | Low, High |
| **PR** - Privileges Required | N, L, H | None, Low, High |
| **UI** - User Interaction | N, R | None, Required |
| **S** - Scope | U, C | Unchanged, Changed |
| **C** - Confidentiality Impact | N, L, H | None, Low, High |
| **I** - Integrity Impact | N, L, H | None, Low, High |
| **A** - Availability Impact | N, L, H | None, Low, High |

### Score Calculation

The calculator follows the official CVSS v3.1 specification:

1. **Exploitability Subscore:**
   ```
   8.22 × AV × AC × PR × UI
   ```

2. **Impact Subscore:**
   ```
   Scope Unchanged: 6.42 × (1 - (1-C) × (1-I) × (1-A))
   Scope Changed: 7.52 × ((1 - (1-C) × (1-I) × (1-A)) - 0.029) - 3.25 × ((1 - (1-C) × (1-I) × (1-A)) - 0.02)^15
   ```

3. **Base Score:**
   ```
   If Impact ≤ 0: 0.0
   Else:
     Scope Unchanged: Roundup(min(Impact + Exploitability, 10))
     Scope Changed: Roundup(min(1.08 × (Impact + Exploitability), 10))
   ```

### CVSS Vector Strings

Results include full CVSS v3.1 vector strings:

```
CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H
```

### Severity Ratings

| Score Range | Severity | Badge Color |
|-------------|----------|-------------|
| 0.0 | None | Gray |
| 0.1-3.9 | Low | Blue |
| 4.0-6.9 | Medium | Yellow |
| 7.0-8.9 | High | Orange |
| 9.0-10.0 | Critical | Red |

### Example Calculations

**Critical RCE (10.0):**
```
AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H
- Network exploitable
- Low complexity
- No privileges required
- No user interaction
- Changed scope (affects other components)
- High impact on all CIA triad
```

**Medium XSS (6.1):**
```
AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N
- Network exploitable
- Low complexity
- No privileges required
- User interaction required (victim clicks link)
- Changed scope (affects different user)
- Low confidentiality/integrity impact
```

### Using the Calculator

**Via Triage Tool (automatic during Phase 3):**

The triage system automatically calls the CVSS calculator during severity assessment. The LLM selects appropriate metric values and receives the calculated score.

**Programmatic Usage:**

```python
from supervisor.triage.cvss_calculator import CVSSCalculator, CVSSMetrics

calculator = CVSSCalculator()

# Define metrics
metrics = CVSSMetrics(
    AV="N",  # Network
    AC="L",  # Low complexity
    PR="N",  # No privileges
    UI="N",  # No user interaction
    S="C",   # Changed scope
    C="H",   # High confidentiality impact
    I="H",   # High integrity impact
    A="H"    # High availability impact
)

# Calculate score
result = calculator.calculate(metrics)
print(f"Score: {result['score']}")           # 10.0
print(f"Severity: {result['severity']}")     # "Critical"
print(f"Vector: {result['vector']}")         # "CVSS:3.1/AV:N/AC:L/..."
```

**From Dictionary:**

```python
result = calculator.calculate_from_dict({
    "AV": "N", "AC": "L", "PR": "N", "UI": "N",
    "S": "C", "C": "H", "I": "H", "A": "H"
})
```

**From Vector String:**

```python
metrics = calculator.parse_vector("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H")
result = calculator.calculate(metrics)
```

### Dashboard Display

Findings display CVSS scores with interactive tooltips:

- **Badge**: Shows score and version (e.g., "9.8 v3.1")
- **Hover Tooltip**: Displays full vector string and metric breakdown
- **Color Coding**: Matches severity level (gray/blue/yellow/orange/red)

---

## Confidence Scoring

### Overview

Each triage phase assigns a **confidence score** (0.0-1.0) reflecting the AI's certainty in its assessment.

### Confidence Factors

Confidence scores are based on four weighted factors:

| Factor | Weight | Description |
|--------|--------|-------------|
| **Reproduction Success** | 40% | Did the exploit work? |
| **Evidence Quality** | 25% | How strong is the evidence? |
| **LLM Certainty** | 20% | How confident was the AI? |
| **Historical Accuracy** | 15% | Matches known patterns? |

### Factor Scales

**Reproduction Success (0.0-1.0):**
- `1.0` - Full exploitation achieved
- `0.5` - Partial success (limited exploitation)
- `0.0` - Failed to reproduce

**Evidence Quality (0.0-1.0):**
- `1.0` - Complete evidence (logs + screenshots + payload)
- `0.5` - Partial evidence (logs only)
- `0.0` - No evidence

**LLM Certainty (0.0-1.0):**
- `1.0` - High certainty, clear indicators
- `0.5` - Moderate certainty, some ambiguity
- `0.0` - Low certainty, significant uncertainty

**Historical Accuracy (0.0-1.0):**
- `1.0` - Exact match to known vulnerability pattern
- `0.5` - Similar to historical findings
- `0.0` - Novel or unknown vulnerability type

### Confidence Ratings

| Score Range | Rating | Badge Color | Interpretation |
|-------------|--------|-------------|----------------|
| 0.8-1.0 | Very High | Green | Highly reliable finding |
| 0.6-0.79 | High | Light Green | Reliable finding |
| 0.4-0.59 | Medium | Yellow | Moderate confidence, review carefully |
| 0.2-0.39 | Low | Orange | Low confidence, likely FP |
| 0.0-0.19 | Very Low | Red | Very low confidence, probably FP |

### Confidence Guidelines per Phase

**Phase 1 (Initial Review):**
- **Very High (0.8-1.0)**: Clear evidence, matches known patterns, meets all validation rules
- **High (0.6-0.79)**: Good evidence, some validation rules met, reasonable exploitation scenario
- **Medium (0.4-0.59)**: Partial evidence, uncertain exploitation, needs reproduction
- **Low (0.2-0.39)**: Weak evidence, multiple validation concerns, likely false positive
- **Very Low (0.0-0.19)**: No evidence, violates validation rules, reject

**Phase 2 (Reproduction):**
- **Very High (0.8-1.0)**: Full reproduction with complete evidence (logs + screenshots + payload)
- **High (0.6-0.79)**: Successful reproduction with strong evidence
- **Medium (0.4-0.59)**: Partial reproduction or incomplete evidence
- **Low (0.2-0.39)**: Failed reproduction, inconsistent results
- **Very Low (0.0-0.19)**: Cannot reproduce, mark as NOT_REPRODUCED

**Phase 3 (Severity Assessment):**
- **Very High (0.8-1.0)**: Clear CVSS metrics, validated impact, strong evidence
- **High (0.6-0.79)**: Reasonable CVSS assessment, confirmed impact
- **Medium (0.4-0.59)**: Uncertain impact assessment, needs validation
- **Low (0.2-0.39)**: Questionable severity, insufficient evidence
- **Very Low (0.0-0.19)**: Cannot assess severity reliably

### Dashboard Display

Confidence scores appear:
- **In findings cards**: Percentage badge next to severity
- **In expanded view**: Full confidence details with rating
- **Color-coded**: Green (>80%), Yellow (50-80%), Red (<50%)

---

## Enhanced Auto-Deduplication

### Overview

The triage system automatically detects duplicate findings by comparing new submissions against historical vulnerabilities.

### Similarity Scoring

Deduplication uses weighted text similarity across four fields:

| Field | Weight | Description |
|-------|--------|-------------|
| **Title** | 40% | Vulnerability title/name |
| **Vuln Type** | 25% | Vulnerability classification |
| **Asset** | 20% | Affected endpoint/component |
| **Description** | 15% | Full description text |

### Similarity Calculation

1. **Normalize Text**: Lowercase, remove special characters
2. **Compute Field Similarity**: SequenceMatcher ratio (0.0-1.0)
3. **Apply Weights**: Weighted average of field similarities
4. **Overall Score**: 0.0 (completely different) to 1.0 (identical)

### Duplicate Threshold

- **≥ 0.80**: Likely duplicate (flagged in Phase 1)
- **0.60-0.79**: Potentially similar (informational warning)
- **< 0.60**: Appears unique

### Phase 1 Integration

During Phase 1, the system:
1. Compares new finding against all historical findings
2. Identifies the most similar existing vulnerability
3. Calculates similarity score with field breakdown
4. Presents similarity analysis to the LLM
5. LLM decides whether to reject as duplicate

### Similarity Analysis Display

```
🔍 SIMILARITY ANALYSIS

Overall Similarity: 87.5% (LIKELY DUPLICATE)

Most Similar Existing Vulnerability:
  ID: vuln_1234567890_abcd
  Title: SQL Injection in /api/users endpoint
  Type: sql_injection
  Asset: https://example.com/api/users
  Status: Confirmed, CVSS: 9.1 (Critical)

Field-Level Breakdown:
  ✓ Title Match: 92% (weight: 40%) → contribution: 36.8%
  ✓ Type Match: 100% (weight: 25%) → contribution: 25.0%
  ✓ Asset Match: 95% (weight: 20%) → contribution: 19.0%
  ✓ Description Match: 45% (weight: 15%) → contribution: 6.7%

⚠️  This finding appears to be a DUPLICATE of an existing vulnerability.
```

### API Usage

```python
from supervisor.vulnerability_storage import VulnerabilityStorage

storage = VulnerabilityStorage("./logs/session_xyz")

new_finding = {
    "title": "SQL Injection in login form",
    "vuln_type": "sql_injection",
    "asset": "https://example.com/login",
    "description": "The login endpoint is vulnerable to SQL injection..."
}

# Check similarity
result = await storage.check_similarity(new_finding)

print(f"Similarity: {result['similarity_score']:.2%}")
print(f"Is Duplicate: {result['is_similar']}")
print(f"Most Similar: {result['most_similar_vuln']['title']}")
print(f"Breakdown: {result['breakdown']}")
```

---

## False Positive Rate Tracking

### Overview

Panoptes tracks false positive rates per session to monitor triage accuracy and identify patterns.

### Tracked Outcomes

| Outcome | Phase | Description |
|---------|-------|-------------|
| **REJECT** | Phase 1 | Failed initial review (validation rules) |
| **NOT_REPRODUCED** | Phase 2 | Failed reproduction attempt |
| **COMPLETED** | Phase 3 | Valid finding (passed all phases) |

### False Positive Calculation

```
FP Count = Phase 1 Rejects + Phase 2 Non-Reproductions
FP Rate = FP Count / Total Triages

Valid Findings = Phase 3 Completions
```

### Statistics Storage

Statistics are stored in `triage_stats.json` within each session directory:

```json
{
  "session_id": "session_xyz",
  "total_triages": 15,
  "phase_1_rejections": 8,
  "phase_2_not_reproduced": 3,
  "phase_3_completions": 4,
  "false_positive_count": 11,
  "false_positive_rate": 0.733,
  "last_updated": "2026-01-15T14:30:00Z",
  "triage_history": [
    {
      "timestamp": "2026-01-15T14:25:00Z",
      "outcome": "REJECT",
      "confidence_score": 0.25,
      "reason": "No evidence of actual vulnerability"
    },
    {
      "timestamp": "2026-01-15T14:28:00Z",
      "outcome": "COMPLETED",
      "confidence_score": 0.92,
      "severity": "high"
    }
  ]
}
```

### Viewing Statistics

**Via API:**
```bash
curl http://localhost:8000/sessions/{session_id}/triage/stats
```

**Response:**
```json
{
  "total_triages": 15,
  "phase_1_rejections": 8,
  "phase_2_not_reproduced": 3,
  "phase_3_completions": 4,
  "false_positive_count": 11,
  "false_positive_rate": 0.733,
  "last_updated": "2026-01-15T14:30:00Z"
}
```

**Via Dashboard:**

Navigate to session → **Triage** tab → FP Rate Statistics grid displays:
- Total Triages
- Valid Findings
- False Positives
- FP Rate (%)

### Interpretation

| FP Rate | Quality | Recommendation |
|---------|---------|----------------|
| < 20% | Excellent | Triage performing optimally |
| 20-40% | Good | Normal operation, monitor trends |
| 40-60% | Fair | Review validation rules, check for noisy agents |
| 60-80% | Poor | Investigate: weak validation rules or poor evidence quality |
| > 80% | Very Poor | Critical issue: review entire triage configuration |

---

## Triage Feedback Loop

### Overview

The feedback loop captures user validation of triage decisions to improve future accuracy.

### Feedback Types

**False Positive Marking:**
```bash
curl -X POST http://localhost:8000/sessions/{session_id}/findings/{finding_id}/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "is_valid": false,
    "comment": "Not exploitable - requires unrealistic user interaction"
  }'
```

**Valid Finding Confirmation:**
```bash
curl -X POST http://localhost:8000/sessions/{session_id}/findings/{finding_id}/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "is_valid": true,
    "comment": "Confirmed critical - escalate to dev team"
  }'
```

### Feedback Storage

Feedback is stored in `triage_feedback.jsonl` (one JSON object per line):

```jsonl
{"timestamp": "2026-01-15T14:35:00Z", "finding_id": "vuln_123", "is_valid": false, "comment": "False positive - no actual vulnerability"}
{"timestamp": "2026-01-15T14:40:00Z", "finding_id": "vuln_456", "is_valid": true, "comment": "Confirmed high severity"}
```

### Feedback Integration into Phase 1

Historical feedback patterns are presented to the Phase 1 LLM:

```
📊 HISTORICAL FEEDBACK PATTERNS

Common Rejection Reasons (top 5):
  1. "No evidence of actual vulnerability" - 12 occurrences
  2. "Cannot reproduce with provided steps" - 8 occurrences
  3. "Self-inflicted vulnerability" - 5 occurrences
  4. "Information disclosure without security impact" - 4 occurrences
  5. "Requires physical access" - 2 occurrences

Vulnerability Types with High FP Rates:
  1. xss - 65% FP rate (13/20 findings)
  2. information_disclosure - 58% FP rate (7/12 findings)
  3. sql_injection - 15% FP rate (3/20 findings)

Red Flag Keywords (appear in rejected findings):
  "theoretical", "potential", "might be", "could allow", "possible",
  "without proof", "unclear", "speculative", "unverified", "assumption"
```

### Continuous Improvement

The feedback loop enables:
1. **Pattern Recognition**: Identify common false positive characteristics
2. **Rule Refinement**: Update validation rules based on feedback trends
3. **Agent Guidance**: Inform future triages about rejection patterns
4. **Quality Metrics**: Track improvement in FP rate over time

---

## Triage Dashboard UI

### Overview

The Triage Dashboard provides a centralized interface for managing vulnerability findings, viewing statistics, and editing validation rules.

### Access

Navigate to any session in the dashboard and click the **Triage** tab (shield icon).

### Dashboard Tabs

**1. Findings Tab (default)**

Displays:
- **FP Rate Statistics Grid**: Total triages, valid findings, false positives, FP rate %
- **Filters**:
  - Severity (Critical/High/Medium/Low/Informational)
  - Confidence Level (High/Medium/Low)
  - Triage Status (Pending/Approved/Rejected)
  - Search (across title, type, asset, description)
- **Findings List**: Card-based display with:
  - Title, type, asset
  - CVSS score with hover tooltip (vector breakdown)
  - Confidence score percentage
  - Severity badge
  - Expand/collapse for full details
  - Reproduction evidence
  - Phase results

**2. Validation Rules Tab**

Provides:
- **Rules List**: Sidebar showing all configured rules by vuln_type
- **Visual Editor**: Common fields (minimum_severity dropdown, require_reproduction checkbox)
- **JSON Editor**: Full rule configuration (required_evidence, forbidden_patterns, etc.)
- **CRUD Operations**: Create, Update, Delete rules
- **Reload Button**: Reload rules from disk
- **Protection**: Cannot delete 'default' rule

### Finding Card Display

**Collapsed View:**
```
┌─────────────────────────────────────────────────────────┐
│ 🔴 SQL Injection in /api/users                          │
│                                                          │
│ Type: sql_injection                                     │
│ Asset: https://example.com/api/users                    │
│                                                          │
│ [9.8 v3.1] [85%] [Critical]                            │
│                                                          │
│ Phase 1: ✓ PROCEED (confidence: 0.90)                  │
│ Phase 2: ✓ REPRODUCED (confidence: 0.85)               │
│ Phase 3: ✓ COMPLETED (CVSS: 9.8/Critical)              │
└─────────────────────────────────────────────────────────┘
```

**Expanded View:**

Adds:
- Full description
- Reproduction steps
- Evidence (HTTP requests, responses, screenshots)
- CVSS vector with metric breakdown tooltip
- Confidence factors breakdown
- Triage phase details
- Copy button (copies all finding data)

### CVSS Tooltip

Hover over CVSS badge to see:
```
CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H

Breakdown:
• Attack Vector: Network (AV:N)
• Attack Complexity: Low (AC:L)
• Privileges Required: None (PR:N)
• User Interaction: None (UI:N)
• Scope: Changed (S:C)
• Confidentiality: High (C:H)
• Integrity: High (I:H)
• Availability: High (A:H)
```

### Filtering and Search

**Severity Filter:**
- Critical (red)
- High (orange)
- Medium (yellow)
- Low (blue)
- Informational (gray)

**Confidence Filter:**
- High (≥ 60%)
- Medium (40-59%)
- Low (< 40%)

**Status Filter:**
- Pending (Phase 1 or 2 in progress)
- Approved (Phase 3 completed)
- Rejected (Phase 1 REJECT or Phase 2 NOT_REPRODUCED)

**Search:**
Full-text search across title, vulnerability type, asset URL, and description.

### Validation Rules Editor

**Sidebar:**
Lists all rules (e.g., `sql_injection`, `xss`, `default`).

**Visual Editor:**
- **Vulnerability Type**: Text input (read-only when editing)
- **Minimum Severity**: Dropdown (low/medium/high/critical)
- **Require Reproduction**: Checkbox

**JSON Editor:**
Full YAML/JSON configuration:
```json
{
  "vuln_type": "sql_injection",
  "required_evidence": [
    "HTTP request with injection payload",
    "Database error or query result"
  ],
  "forbidden_patterns": [
    "Generic error without proof"
  ],
  "minimum_severity": "medium",
  "require_reproduction": true,
  "auto_reject_conditions": [
    "No SQL query demonstrated"
  ],
  "custom_checks": {
    "verify_data_exfiltration": true
  }
}
```

**Actions:**
- **Create Rule**: Click "New Rule", enter vuln_type, configure
- **Update Rule**: Edit fields, click "Save Rule"
- **Delete Rule**: Click "Delete Rule" (cannot delete 'default')
- **Reload**: Click "Reload Rules" to refresh from disk

---

## API Reference

### Triage Statistics

**GET /sessions/{session_id}/triage/stats**

Get false positive rate statistics for a session.

**Response:**
```json
{
  "total_triages": 15,
  "phase_1_rejections": 8,
  "phase_2_not_reproduced": 3,
  "phase_3_completions": 4,
  "false_positive_count": 11,
  "false_positive_rate": 0.733,
  "last_updated": "2026-01-15T14:30:00Z",
  "triage_history": [...]
}
```

### Triage Feedback

**POST /sessions/{session_id}/findings/{finding_id}/feedback**

Submit user feedback on a triage decision.

**Request:**
```json
{
  "is_valid": false,
  "comment": "Not exploitable - requires unrealistic scenario"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Feedback recorded successfully"
}
```

### Validation Rules

**GET /triage/rules**

List all validation rules.

**Response:**
```json
{
  "rules": {
    "sql_injection": {...},
    "xss": {...},
    "default": {...}
  }
}
```

**GET /triage/rules/{vuln_type}**

Get a specific validation rule.

**POST /triage/rules**

Create a new validation rule.

**Request:**
```json
{
  "vuln_type": "command_injection",
  "required_evidence": ["Command execution proof"],
  "minimum_severity": "high",
  "require_reproduction": true
}
```

**PUT /triage/rules/{vuln_type}**

Update an existing validation rule.

**DELETE /triage/rules/{vuln_type}**

Delete a validation rule (cannot delete 'default').

**POST /triage/rules/reload**

Reload all validation rules from disk.

---

## Best Practices

### Validation Rule Design

1. **Be Specific**: Define clear, actionable required evidence
2. **Use Forbidden Patterns**: Catch common false positives early
3. **Set Appropriate Minimums**: Don't waste time on low-severity noise
4. **Leverage Custom Checks**: Add vulnerability-specific validation
5. **Iterate**: Update rules based on feedback trends

### CVSS Assessment

1. **Follow FIRST.org Spec**: Use official definitions for metrics
2. **Document Assumptions**: Note scope and impact reasoning
3. **Consider Real-World Impact**: Don't inflate scores without justification
4. **Use Changed Scope Carefully**: Only when vulnerability affects other components

### Confidence Scoring

1. **Be Honest**: Low confidence is better than false confidence
2. **Require Evidence**: High confidence requires strong reproduction evidence
3. **Consider Historical Patterns**: Known vulnerability types score higher
4. **Update Based on Feedback**: Adjust confidence guidelines over time

### Deduplication

1. **Review High Similarity (>80%)**: Likely duplicates, reject unless new context
2. **Investigate Medium Similarity (60-80%)**: Check for variations or new attack vectors
3. **Accept Low Similarity (<60%)**: Appears unique, proceed with triage

### Feedback Loop

1. **Provide Context**: Add meaningful comments to feedback
2. **Be Consistent**: Use similar language for similar issues
3. **Update Rules**: Refine validation rules based on feedback patterns
4. **Monitor FP Rate**: Track improvement over time

---

## Troubleshooting

### High False Positive Rate

**Symptoms:** FP rate > 60%

**Diagnosis:**
1. Check validation rules: Are they too lenient?
2. Review Phase 1 rejections: What patterns appear?
3. Examine agent evidence: Is evidence quality low?

**Solutions:**
- Tighten validation rules for common FP types
- Add forbidden patterns for recurring false positives
- Update agent system prompts to require stronger evidence
- Increase minimum severity thresholds

### Duplicate Findings Getting Through

**Symptoms:** Similar findings not flagged as duplicates

**Diagnosis:**
1. Check similarity scores: Are they below 0.80 threshold?
2. Review field normalization: Are variations causing low similarity?
3. Examine asset URLs: Are they slightly different (paths, params)?

**Solutions:**
- Adjust similarity threshold (lower if too strict)
- Normalize URLs (strip query params, trailing slashes)
- Use fuzzy matching for asset field
- Update deduplication logic for edge cases

### Low Confidence Scores

**Symptoms:** Most findings have confidence < 0.60

**Diagnosis:**
1. Check reproduction success rate: Are agents failing to exploit?
2. Review evidence quality: Is evidence incomplete (no screenshots)?
3. Examine LLM certainty: Are prompts unclear?

**Solutions:**
- Improve agent exploitation capabilities
- Require complete evidence (logs + screenshots + payload)
- Refine system prompts for clearer guidance
- Adjust confidence factor weights

### CVSS Scores Seem Incorrect

**Symptoms:** Scores don't match expected severity

**Diagnosis:**
1. Review CVSS vector: Are metrics accurate?
2. Check scope: Is Changed scope justified?
3. Verify impact: Are CIA values realistic?

**Solutions:**
- Provide CVSS calculation guidelines in Phase 3 prompt
- Add validation logic for common metric combinations
- Include CVSS examples in system prompts
- Manual review of extreme scores (0.0, 10.0)

---

## Integration with Existing Workflow

The enhanced triage system integrates seamlessly with Panoptes' existing 3-phase workflow:

1. **Supervisor receives finding** from Codex agent
2. **Phase 1 (Initial Review)** with validation rules and deduplication
3. **Phase 2 (Reproduction)** with evidence collection
4. **Phase 3 (Severity Assessment)** with CVSS calculation and confidence scoring
5. **Store vulnerability** with confidence score and CVSS in `vulnerabilities.jsonl`
6. **Track statistics** in `triage_stats.json`
7. **Display in dashboard** with filters, search, and CVSS/confidence display
8. **User provides feedback** via API or UI
9. **Feedback informs future triages** through pattern analysis

No configuration changes required - all features are enabled by default.

---

## Performance Considerations

### Validation Rules

- **Load Time**: Rules loaded once at startup (~50ms for 10 rules)
- **Lookup Time**: O(1) hash lookup by vuln_type
- **Memory**: Minimal (~1KB per rule)

### CVSS Calculation

- **Calculation Time**: <1ms per score (pure math, no LLM calls)
- **Caching**: Not needed (calculation is fast)

### Deduplication

- **Comparison Time**: O(n) where n = historical findings count
- **Optimization**: Use indexed JSONL for large datasets
- **Typical Performance**: <100ms for 1000 historical findings

### Confidence Scoring

- **Calculation Time**: <1ms (weighted average)
- **LLM Impact**: None (score computed from factors, not via LLM)

### Feedback Storage

- **Write Time**: O(1) append to JSONL (~10ms)
- **Read Time**: O(n) for pattern analysis (done during Phase 1 only)
- **Storage**: ~500 bytes per feedback entry

---

## Future Enhancements

Potential improvements for future releases:

1. **Machine Learning**: Train ML models on feedback data for automated FP detection
2. **Bulk Feedback**: Allow bulk "mark as FP" operations in dashboard
3. **Feedback Voting**: Multiple users vote on validity (majority rules)
4. **Historical Trends**: Visualize FP rate trends over time
5. **Rule Templates**: Provide pre-built rules for common vulnerability types
6. **CVSS v4.0**: Add support for CVSS v4.0 when widely adopted
7. **Contextual Deduplication**: Use LLM to detect semantic duplicates (not just text similarity)
8. **Auto-Rule Generation**: Suggest validation rules based on feedback patterns
9. **Confidence Calibration**: Adjust confidence scoring based on historical accuracy
10. **Integration Testing**: Automated end-to-end triage validation tests

---

## Additional Resources

- [CVSS v3.1 Specification](https://www.first.org/cvss/v3.1/specification-document)
- [CVSS Calculator](https://www.first.org/cvss/calculator/3.1)
- [Supervisor Usage Guide](supervisor-usage.md)
- [API Reference](api-reference.md)
- [Dashboard Guide](../README.md#usage)
