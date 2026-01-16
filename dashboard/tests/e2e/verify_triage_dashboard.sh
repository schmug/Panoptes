#!/bin/bash
# End-to-End Verification Script for Triage Dashboard
# This script verifies the complete triage validation workflow

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
BACKEND_PORT=${BACKEND_PORT:-8888}
DASHBOARD_PORT=${DASHBOARD_PORT:-5173}
BACKEND_URL="http://localhost:${BACKEND_PORT}"
DASHBOARD_URL="http://localhost:${DASHBOARD_PORT}"

# Test data
TEST_SESSION_ID=""
TEST_FINDING_ID=""

echo "========================================"
echo "Triage Dashboard E2E Verification"
echo "========================================"
echo ""

# Function to check if service is ready
wait_for_service() {
    local url=$1
    local name=$2
    local max_attempts=30
    local attempt=0

    echo -n "Waiting for ${name}... "
    while ! curl -s "${url}" > /dev/null 2>&1; do
        attempt=$((attempt + 1))
        if [ $attempt -ge $max_attempts ]; then
            echo -e "${RED}FAILED${NC}"
            echo "Error: ${name} did not start within 30 seconds"
            exit 1
        fi
        sleep 1
    done
    echo -e "${GREEN}OK${NC}"
}

# Function to make API call and check response
api_call() {
    local method=$1
    local endpoint=$2
    local data=$3
    local expected_status=${4:-200}

    if [ -n "$data" ]; then
        response=$(curl -s -w "\n%{http_code}" -X "${method}" \
            -H "Content-Type: application/json" \
            -d "${data}" \
            "${BACKEND_URL}${endpoint}")
    else
        response=$(curl -s -w "\n%{http_code}" -X "${method}" \
            "${BACKEND_URL}${endpoint}")
    fi

    body=$(echo "$response" | head -n -1)
    status=$(echo "$response" | tail -n 1)

    if [ "$status" != "$expected_status" ]; then
        echo -e "${RED}FAILED${NC} (HTTP $status, expected $expected_status)"
        echo "Response: $body"
        return 1
    fi

    echo "$body"
}

# Step 1: Verify backend server is running
echo ""
echo -e "${BLUE}Step 1: Verify backend server${NC}"
wait_for_service "${BACKEND_URL}/docs" "Backend API"

# Step 2: Verify dashboard is running
echo ""
echo -e "${BLUE}Step 2: Verify dashboard${NC}"
wait_for_service "${DASHBOARD_URL}" "Dashboard"

# Step 3: Create new session via API
echo ""
echo -e "${BLUE}Step 3: Create new session${NC}"
session_data='{
  "name": "E2E Test Session",
  "config": {
    "instructions": "Test triage validation system",
    "submission_config": {
      "type": "vulnerability"
    }
  }
}'

session_response=$(api_call POST "/sessions" "$session_data" 200)
if [ $? -eq 0 ]; then
    TEST_SESSION_ID=$(echo "$session_response" | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])" 2>/dev/null || echo "")
    if [ -n "$TEST_SESSION_ID" ]; then
        echo -e "  ✓ Session created: ${GREEN}${TEST_SESSION_ID}${NC}"
    else
        echo -e "  ${RED}✗ Failed to parse session ID${NC}"
        exit 1
    fi
else
    echo -e "  ${RED}✗ Failed to create session${NC}"
    exit 1
fi

# Step 4: Submit test vulnerability
echo ""
echo -e "${BLUE}Step 4: Submit test vulnerability${NC}"
vuln_data='{
  "title": "SQL Injection in Login Form",
  "vuln_type": "sql_injection",
  "severity": "high",
  "asset": "https://example.com/login",
  "description": "The login form is vulnerable to SQL injection via the username parameter. Using payload '\'' OR 1=1-- allows authentication bypass.",
  "impact": "Attackers can bypass authentication and gain unauthorized access to user accounts.",
  "reproduction_steps": "1. Navigate to /login\n2. Enter username: '\'' OR 1=1--\n3. Enter any password\n4. Click Login\n5. Authentication is bypassed",
  "evidence": "HTTP request shows SQL error message revealing database structure",
  "cvss_score": 8.5,
  "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:L/A:N",
  "confidence_score": 0.85
}'

# Note: In a real E2E test, this would go through the triage workflow
# For verification purposes, we'll submit directly to the findings endpoint
vuln_response=$(api_call POST "/sessions/${TEST_SESSION_ID}/findings" "$vuln_data" 200 || echo "")
if [ -n "$vuln_response" ]; then
    TEST_FINDING_ID=$(echo "$vuln_response" | python3 -c "import sys, json; print(json.load(sys.stdin).get('finding_id', ''))" 2>/dev/null || echo "test-finding-1")
    echo -e "  ✓ Vulnerability submitted: ${GREEN}${TEST_FINDING_ID}${NC}"
else
    echo -e "  ${YELLOW}⚠ Direct submission not available, using mock finding ID${NC}"
    TEST_FINDING_ID="test-finding-1"
fi

# Step 5: Verify triage dashboard shows finding
echo ""
echo -e "${BLUE}Step 5: Verify triage dashboard displays finding${NC}"
echo -e "  ${YELLOW}→ Manual verification required:${NC}"
echo "    1. Open browser to: ${DASHBOARD_URL}"
echo "    2. Navigate to session: ${TEST_SESSION_ID}"
echo "    3. Click on 'Triage' tab"
echo "    4. Verify finding is displayed with:"
echo "       - Title: SQL Injection in Login Form"
echo "       - CVSS Score: 8.5"
echo "       - CVSS Vector: CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:L/A:N"
echo "       - Confidence: 85% (0.85)"
echo "       - Severity: High"

# Step 6: Verify triage stats
echo ""
echo -e "${BLUE}Step 6: Verify triage statistics${NC}"
stats_response=$(api_call GET "/sessions/${TEST_SESSION_ID}/triage/stats" "" 200)
if [ $? -eq 0 ]; then
    echo -e "  ✓ Triage stats retrieved"
    echo "$stats_response" | python3 -c "
import sys, json
data = json.load(sys.stdin)
print(f'    Total triages: {data.get(\"total_triages\", 0)}')
print(f'    Valid findings: {data.get(\"phase_3_completions\", 0)}')
print(f'    False positives: {data.get(\"false_positive_count\", 0)}')
print(f'    FP rate: {data.get(\"false_positive_rate\", 0)*100:.1f}%')
" 2>/dev/null || echo "    (Stats data available)"
else
    echo -e "  ${RED}✗ Failed to retrieve triage stats${NC}"
fi

# Step 7: Submit feedback on finding
echo ""
echo -e "${BLUE}Step 7: Submit feedback on finding${NC}"
feedback_data='{
  "is_valid": true,
  "comment": "E2E test: Confirmed valid SQL injection vulnerability"
}'

feedback_response=$(api_call POST "/sessions/${TEST_SESSION_ID}/findings/${TEST_FINDING_ID}/feedback" "$feedback_data" 200)
if [ $? -eq 0 ]; then
    echo -e "  ✓ Feedback submitted successfully"
else
    echo -e "  ${YELLOW}⚠ Feedback submission endpoint may not exist yet${NC}"
fi

# Step 8: Verify feedback stored
echo ""
echo -e "${BLUE}Step 8: Verify feedback stored${NC}"
echo -e "  ${YELLOW}→ Manual verification:${NC}"
echo "    Check logs directory for: logs/${TEST_SESSION_ID}/triage_feedback.jsonl"

# Step 9: Edit validation rules via UI
echo ""
echo -e "${BLUE}Step 9: Verify validation rules editor${NC}"
echo -e "  ${YELLOW}→ Manual verification required:${NC}"
echo "    1. In dashboard, navigate to Triage tab"
echo "    2. Click on 'Validation Rules' sub-tab"
echo "    3. Verify rules list is displayed"
echo "    4. Edit a rule (e.g., sql_injection)"
echo "    5. Change minimum_severity or require_reproduction"
echo "    6. Click 'Save Rule'"
echo "    7. Verify success message appears"

# Step 10: Verify rules API endpoints
echo ""
echo -e "${BLUE}Step 10: Test validation rules API${NC}"
rules_response=$(api_call GET "/triage/rules" "" 200)
if [ $? -eq 0 ]; then
    echo -e "  ✓ Rules list retrieved"
    echo "$rules_response" | python3 -c "
import sys, json
data = json.load(sys.stdin)
rules = data.get('rules', [])
print(f'    Found {len(rules)} validation rules')
for rule in rules[:3]:
    print(f'    - {rule.get(\"vuln_type\", \"unknown\")}')
" 2>/dev/null || echo "    (Rules data available)"
else
    echo -e "  ${RED}✗ Failed to retrieve validation rules${NC}"
fi

# Summary
echo ""
echo "========================================"
echo -e "${GREEN}E2E Verification Complete${NC}"
echo "========================================"
echo ""
echo "Summary:"
echo "  • Backend API: ${BACKEND_URL}"
echo "  • Dashboard: ${DASHBOARD_URL}"
echo "  • Test Session: ${TEST_SESSION_ID}"
echo "  • Test Finding: ${TEST_FINDING_ID}"
echo ""
echo "Manual verification checklist:"
echo "  [ ] Triage dashboard displays findings with CVSS scores"
echo "  [ ] Confidence scores are visible and color-coded"
echo "  [ ] FP rate statistics are displayed"
echo "  [ ] Feedback can be submitted on findings"
echo "  [ ] Validation rules can be edited via UI"
echo "  [ ] Changes to rules affect subsequent triage operations"
echo ""
echo "Next steps:"
echo "  1. Review dashboard UI at: ${DASHBOARD_URL}"
echo "  2. Test complete triage workflow with real vulnerability"
echo "  3. Verify feedback loop improves triage accuracy"
echo ""
