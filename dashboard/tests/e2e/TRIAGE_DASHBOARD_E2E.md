# Triage Dashboard End-to-End Verification

This document describes the complete end-to-end verification process for the enhanced triage validation system.

## Overview

The E2E verification validates the complete workflow:
1. Backend API serving triage data
2. Dashboard displaying findings with CVSS and confidence scores
3. Feedback loop for improving triage accuracy
4. Validation rules editor for configuring triage behavior

## Prerequisites

### Backend Setup
```bash
# Activate Python environment
source .venv/bin/activate

# Start backend API
uvicorn supervisor.api.main:app --host 0.0.0.0 --port 8000
```

Backend will be available at: http://localhost:8000
API docs: http://localhost:8000/docs

### Dashboard Setup
```bash
# Install dashboard dependencies
cd dashboard
npm install

# Start development server
npm run dev
```

Dashboard will be available at: http://localhost:5173 (or http://localhost:3000)

## Automated Verification Script

Run the automated verification script:
```bash
./tests/e2e/verify_triage_dashboard.sh
```

This script will:
- ✅ Verify backend and dashboard are running
- ✅ Create a test session via API
- ✅ Submit a test vulnerability
- ✅ Check triage statistics endpoint
- ✅ Submit feedback on findings
- ✅ Verify validation rules API

## Manual Verification Steps

### Step 1: Create Session and Submit Vulnerability

Using the API (curl or Postman):

```bash
# Create session
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "name": "E2E Test",
    "config": {
      "instructions": "Test triage validation",
      "submission_config": {"type": "vulnerability"}
    }
  }'

# Note the session ID from response
SESSION_ID="<session_id_from_response>"

# Submit a vulnerability for triage
curl -X POST http://localhost:8000/sessions/${SESSION_ID}/findings \
  -H "Content-Type: application/json" \
  -d '{
    "title": "SQL Injection in Login Form",
    "vuln_type": "sql_injection",
    "severity": "high",
    "asset": "https://example.com/login",
    "description": "Login form vulnerable to SQL injection",
    "impact": "Authentication bypass",
    "reproduction_steps": "1. Enter username: '\'' OR 1=1--\n2. Click login",
    "cvss_score": 8.5,
    "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:L/A:N",
    "confidence_score": 0.85
  }'
```

### Step 2: Verify Dashboard Display

Open dashboard in browser: http://localhost:5173

1. **Navigate to Session:**
   - Click on the test session from the sessions list
   - Should see session details

2. **Open Triage Tab:**
   - Click on "Triage" tab in the session view
   - Should see triage dashboard

3. **Verify Finding Display:**
   - Finding card should show:
     - ✅ Title: "SQL Injection in Login Form"
     - ✅ Severity badge: "High" (orange color)
     - ✅ CVSS score: "8.5 v3.1"
     - ✅ CVSS vector string displayed
     - ✅ Confidence score: "85%" (green badge for high confidence)
     - ✅ Description and details visible when expanded

4. **Verify CVSS Tooltip:**
   - Hover over CVSS score
   - Should see tooltip with metric breakdown:
     - Attack Vector: Network
     - Attack Complexity: Low
     - Privileges Required: None
     - User Interaction: None
     - Scope: Unchanged
     - Confidentiality: High
     - Integrity: Low
     - Availability: None

### Step 3: Verify Triage Statistics

In the triage dashboard, check the statistics grid at the top:

- ✅ **Total Triages:** Count of all triage operations
- ✅ **Valid Findings:** Count of Phase 3 completions
- ✅ **False Positives:** Count of rejections
- ✅ **FP Rate:** Percentage displayed (e.g., "15.3%")

Statistics should update when:
- New findings are triaged
- Feedback is submitted
- Triage phases complete

### Step 4: Test Filtering

Test the filter controls:

1. **Severity Filter:**
   - Click severity dropdown
   - Select "High"
   - Only high-severity findings should display
   - Clear filter with "Clear Filters" button

2. **Confidence Filter:**
   - Select "High (>80%)"
   - Only findings with confidence > 80% should display

3. **Search:**
   - Enter "SQL" in search box
   - Only SQL-related findings should display

### Step 5: Submit Feedback

1. **Expand a finding card**
2. **Click feedback buttons (if implemented)** or use API:

```bash
# Submit positive feedback
curl -X POST http://localhost:8000/sessions/${SESSION_ID}/findings/${FINDING_ID}/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "is_valid": true,
    "comment": "Confirmed valid vulnerability"
  }'
```

3. **Verify feedback stored:**
   - Check `logs/${SESSION_ID}/triage_feedback.jsonl`
   - Should contain feedback entry with timestamp

4. **Verify FP rate updated:**
   - Refresh dashboard
   - FP rate statistics should reflect feedback

### Step 6: Edit Validation Rules

1. **Click "Validation Rules" tab** (within Triage dashboard)

2. **Verify rules list:**
   - Should see list of vulnerability types
   - At least: sql_injection, xss, default

3. **Select a rule** (e.g., sql_injection)

4. **Edit visual fields:**
   - Change "Minimum Severity" dropdown (e.g., High → Critical)
   - Toggle "Require Reproduction" checkbox
   - Observe JSON editor updates in sync

5. **Edit JSON directly:**
   - Modify the JSON in the textarea
   - Add custom validation criteria
   ```json
   {
     "minimum_severity": "high",
     "require_reproduction": true,
     "require_evidence_types": ["http_request", "screenshot"],
     "minimum_confidence": 0.7
   }
   ```

6. **Save rule:**
   - Click "Save Rule" button
   - Should see success message
   - Verify changes persisted

7. **Create new rule:**
   - Click "Create New Rule"
   - Enter vulnerability type (e.g., "command_injection")
   - Set configuration
   - Save
   - Verify appears in rules list

8. **Delete rule:**
   - Select a non-default rule
   - Click "Delete Rule"
   - Confirm deletion
   - Should not allow deleting "default" rule

### Step 7: Verify Rules Applied to Triage

1. **Submit a new vulnerability** that doesn't meet the updated rule criteria
   - E.g., if sql_injection now requires "Critical" severity
   - Submit with "High" severity

2. **Observe triage Phase 1:**
   - Should see validation rule requirements in triage prompt
   - Finding should be rejected if it doesn't meet criteria

3. **Check triage logs:**
   - Logs should show rule validation
   - Rejection reason should mention validation rule failure

### Step 8: Test Deduplication

1. **Submit duplicate vulnerability:**
   ```bash
   curl -X POST http://localhost:8000/sessions/${SESSION_ID}/findings \
     -H "Content-Type: application/json" \
     -d '{
       "title": "SQL Injection in Login Form",
       "vuln_type": "sql_injection",
       "asset": "https://example.com/login",
       "description": "The login form allows SQL injection attacks"
     }'
   ```

2. **Verify similarity detection:**
   - Triage Phase 1 should detect high similarity (>80%)
   - Should show similarity score and matched finding
   - Should likely reject as duplicate

3. **Check dashboard:**
   - Finding should show as rejected
   - Rejection reason should mention duplicate

## Expected Outcomes

### ✅ Success Criteria

All of the following should work correctly:

1. **Display:**
   - ✅ CVSS scores displayed with version badge
   - ✅ CVSS vector strings shown with hover tooltip
   - ✅ Confidence scores visible with color-coding
   - ✅ FP rate statistics accurate

2. **Filtering:**
   - ✅ Severity filter works
   - ✅ Confidence filter works
   - ✅ Search functionality works
   - ✅ Multiple filters can be combined

3. **Feedback:**
   - ✅ Feedback can be submitted via API
   - ✅ Feedback stored in JSONL file
   - ✅ FP rate updates after feedback

4. **Validation Rules:**
   - ✅ Rules can be listed via API and UI
   - ✅ Rules can be created, updated, deleted
   - ✅ Visual editor syncs with JSON editor
   - ✅ Default rule cannot be deleted
   - ✅ Rules are applied in triage Phase 1

5. **Deduplication:**
   - ✅ Duplicate findings are detected
   - ✅ Similarity scores are calculated
   - ✅ High similarity triggers rejection

### ❌ Common Issues

If verification fails, check:

1. **Backend not starting:**
   - Check Python dependencies: `uv sync`
   - Check for port conflicts: `lsof -i :8000`
   - Review backend logs for errors

2. **Dashboard not loading:**
   - Check Node dependencies: `npm install`
   - Check console for errors (F12)
   - Verify backend API is accessible

3. **CVSS not displaying:**
   - Check if vulnerability has `cvss_score` and `cvss_vector` fields
   - Verify FindingsTab.jsx has CvssDisplay component
   - Check browser console for errors

4. **Confidence scores missing:**
   - Verify vulnerability has `confidence_score` field (0.0-1.0)
   - Check if confidence badge CSS is loaded
   - Verify getConfidenceLevel() function exists

5. **Rules editor not working:**
   - Check /triage/rules API endpoint
   - Verify ValidationRulesEditor component is imported
   - Check browser console for API errors

## API Endpoints Reference

### Triage Statistics
```
GET /sessions/{session_id}/triage/stats
```
Returns: total_triages, phase_1_rejections, phase_2_not_reproduced, phase_3_completions, false_positive_count, false_positive_rate

### Validation Rules
```
GET /triage/rules - List all rules
GET /triage/rules/{vuln_type} - Get specific rule
POST /triage/rules - Create new rule
PUT /triage/rules/{vuln_type} - Update rule
DELETE /triage/rules/{vuln_type} - Delete rule
POST /triage/rules/reload - Reload from disk
```

### Feedback
```
POST /sessions/{session_id}/findings/{finding_id}/feedback
Body: {"is_valid": true, "comment": "..."}
```

## Troubleshooting

### Backend Issues
```bash
# Check backend logs
tail -f logs/supervisor_session_*/supervisor.log

# Verify API is responding
curl http://localhost:8000/docs
```

### Dashboard Issues
```bash
# Check dashboard build
cd dashboard && npm run build

# Check for linting errors
npm run lint

# Start with verbose logging
npm run dev -- --debug
```

### Database Issues
```bash
# Check vulnerability storage
cat logs/supervisor_session_*/vulnerabilities.jsonl | jq .

# Check triage feedback
cat logs/supervisor_session_*/triage_feedback.jsonl | jq .

# Check triage stats
cat logs/supervisor_session_*/triage_stats.json | jq .
```

## Continuous Integration

The E2E verification should be automated in CI with:

```yaml
# .github/workflows/e2e-tests.yml
- name: E2E Triage Dashboard Tests
  run: |
    # Start services
    uvicorn supervisor.api.main:app --host 0.0.0.0 --port 8000 &
    cd dashboard && npm run dev &

    # Wait for services
    sleep 10

    # Run E2E tests
    ./tests/e2e/verify_triage_dashboard.sh

    # Or use Playwright/Cypress for browser automation
    npx playwright test tests/e2e/triage-dashboard.spec.ts
```

## Next Steps

After successful E2E verification:

1. ✅ Mark subtask-9-2 as completed
2. ✅ Update build-progress.txt
3. ✅ Commit changes
4. ✅ Move to subtask-9-3 (documentation updates)
5. ✅ Prepare for final QA sign-off

## References

- [Triage Manager](../../supervisor/triage/triage_manager.py)
- [CVSS Calculator](../../supervisor/triage/cvss_calculator.py)
- [Confidence Scorer](../../supervisor/triage/confidence_scorer.py)
- [Validation Rules](../../supervisor/triage/validation_rules.py)
- [False Positive Tracker](../../supervisor/triage/false_positive_tracker.py)
- [Triage Dashboard Component](../../dashboard/src/components/TriageDashboard.jsx)
- [Validation Rules Editor](../../dashboard/src/components/ValidationRulesEditor.jsx)
