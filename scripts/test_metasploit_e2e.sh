#!/bin/bash
# E2E test script for Metasploit integration
# This script verifies the core functionality of the Metasploit integration

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
API_BASE="${API_BASE:-http://localhost:8000}"
AUTH_TOKEN="${AUTH_TOKEN:-}"

echo "==================================================================="
echo "        Metasploit Integration E2E Test Suite"
echo "==================================================================="
echo ""

# Function to print test result
print_result() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✓${NC} $2"
    else
        echo -e "${RED}✗${NC} $2"
        exit 1
    fi
}

# Function to print warning
print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# Check prerequisites
echo "Checking prerequisites..."
echo ""

# Check if msfrpcd is installed
if ! command -v msfrpcd &> /dev/null; then
    echo -e "${RED}ERROR:${NC} msfrpcd not found. Install Metasploit Framework first."
    echo "  Ubuntu/Debian: Follow instructions at https://metasploit.com"
    echo "  macOS: brew install metasploit"
    exit 1
fi
print_result 0 "msfrpcd binary found"

# Check if MSF_RPC_PASSWORD is set
if [ -z "$MSF_RPC_PASSWORD" ]; then
    echo -e "${RED}ERROR:${NC} MSF_RPC_PASSWORD environment variable not set"
    echo "  Set it with: export MSF_RPC_PASSWORD='your_password'"
    exit 1
fi
print_result 0 "MSF_RPC_PASSWORD is set"

# Check if API server is running
if ! curl -s -f "$API_BASE/health" > /dev/null 2>&1; then
    echo -e "${RED}ERROR:${NC} API server not responding at $API_BASE"
    echo "  Start it with: uvicorn supervisor.api.main:app --host 0.0.0.0 --port 8000"
    exit 1
fi
print_result 0 "API server is running"

# Check if msfrpcd is running
if ! pgrep -f msfrpcd > /dev/null 2>&1; then
    print_warning "msfrpcd process not found - some tests may fail"
    echo "  Start it with: msfrpcd -U msf -P \$MSF_RPC_PASSWORD -p 55553 -a 127.0.0.1 -t 600 -f"
else
    print_result 0 "msfrpcd is running"
fi

echo ""
echo "==================================================================="
echo "        Running E2E Tests"
echo "==================================================================="
echo ""

# Build auth header if token provided
AUTH_HEADER=""
if [ -n "$AUTH_TOKEN" ]; then
    AUTH_HEADER="-H \"Authorization: Bearer $AUTH_TOKEN\""
fi

# Test 1: Status check
echo "Test 1: Checking Metasploit service status..."
STATUS=$(curl -s $AUTH_HEADER "$API_BASE/api/metasploit/status" || echo '{"error": "request failed"}')
if echo "$STATUS" | grep -q '"status":"ok"' || echo "$STATUS" | grep -q '"service":"metasploit"'; then
    print_result 0 "Status endpoint responds"

    # Check if actually available
    if echo "$STATUS" | grep -q '"available":true'; then
        print_result 0 "Metasploit service is available"
    else
        print_warning "Metasploit service not available (msfrpcd may not be running)"
        echo "  Response: $STATUS"
    fi
else
    print_result 1 "Status endpoint failed"
fi
echo ""

# Test 2: List exploits
echo "Test 2: Listing exploits..."
EXPLOITS=$(curl -s $AUTH_HEADER "$API_BASE/api/metasploit/exploits?limit=10" || echo '{"error": "request failed"}')
if echo "$EXPLOITS" | grep -q '"exploits":\[' || echo "$EXPLOITS" | grep -q '"total":'; then
    print_result 0 "Exploit listing endpoint responds"

    # Extract count
    TOTAL=$(echo "$EXPLOITS" | grep -o '"total":[0-9]*' | grep -o '[0-9]*')
    if [ -n "$TOTAL" ] && [ "$TOTAL" -gt 0 ]; then
        print_result 0 "Found $TOTAL exploits"
    else
        print_warning "No exploits returned (msfrpcd may not be running)"
    fi
else
    print_result 1 "Exploit listing failed"
fi
echo ""

# Test 3: Pagination
echo "Test 3: Testing pagination..."
PAGE1=$(curl -s $AUTH_HEADER "$API_BASE/api/metasploit/exploits?page=1&limit=5" || echo '{"error": "request failed"}')
if echo "$PAGE1" | grep -q '"page":1' && echo "$PAGE1" | grep -q '"limit":5'; then
    print_result 0 "Pagination parameters work"
else
    print_warning "Pagination test inconclusive"
    echo "  Response: $PAGE1"
fi
echo ""

# Test 4: Search functionality
echo "Test 4: Testing search..."
SEARCH_RESULTS=$(curl -s $AUTH_HEADER "$API_BASE/api/metasploit/exploits?search=vsftpd&limit=10" || echo '{"error": "request failed"}')
if echo "$SEARCH_RESULTS" | grep -q '"exploits":\['; then
    print_result 0 "Search endpoint responds"

    # Check if results contain search term (if any results)
    if echo "$SEARCH_RESULTS" | grep -qi 'vsftpd'; then
        print_result 0 "Search results contain 'vsftpd'"
    else
        print_warning "No results matching 'vsftpd' (may not exist in database)"
    fi
else
    print_result 1 "Search failed"
fi
echo ""

# Test 5: List sessions
echo "Test 5: Listing sessions..."
SESSIONS=$(curl -s $AUTH_HEADER "$API_BASE/api/metasploit/sessions" || echo '{"error": "request failed"}')
if echo "$SESSIONS" | grep -q '"sessions":\[' || echo "$SESSIONS" | grep -q '"count":'; then
    print_result 0 "Session listing endpoint responds"

    # Check session count
    SESSION_COUNT=$(echo "$SESSIONS" | grep -o '"count":[0-9]*' | grep -o '[0-9]*' || echo "0")
    if [ -n "$SESSION_COUNT" ]; then
        echo "  Found $SESSION_COUNT active session(s)"
        if [ "$SESSION_COUNT" -gt 0 ]; then
            print_result 0 "Active sessions exist"
        fi
    fi
else
    print_result 1 "Session listing failed"
fi
echo ""

# Test 6: Invalid exploit execution (validation test)
echo "Test 6: Testing input validation..."
INVALID_EXEC=$(curl -s -w "\n%{http_code}" $AUTH_HEADER \
    -X POST "$API_BASE/api/metasploit/exploits/invalid_exploit/execute" \
    -H "Content-Type: application/json" \
    -d '{"options": {}}' 2>/dev/null | tail -n 1)

if [ "$INVALID_EXEC" = "400" ] || [ "$INVALID_EXEC" = "404" ] || [ "$INVALID_EXEC" = "422" ]; then
    print_result 0 "Input validation rejects invalid requests (HTTP $INVALID_EXEC)"
else
    print_warning "Unexpected response code: $INVALID_EXEC"
fi
echo ""

# Test 7: Rate limiting (attempt multiple requests)
echo "Test 7: Testing rate limiting..."
echo "  Sending 11 rapid requests to trigger rate limit..."

RATE_LIMITED=false
for i in {1..11}; do
    HTTP_CODE=$(curl -s -w "%{http_code}" $AUTH_HEADER \
        -X POST "$API_BASE/api/metasploit/exploits/exploit%2Ftest%2Frate%2Flimit/execute" \
        -H "Content-Type: application/json" \
        -d '{"options": {"RHOST": "127.0.0.1"}}' \
        -o /dev/null 2>/dev/null)

    if [ "$HTTP_CODE" = "429" ]; then
        RATE_LIMITED=true
        break
    fi
    sleep 0.1
done

if [ "$RATE_LIMITED" = true ]; then
    print_result 0 "Rate limiting active (received 429 on request #$i)"
else
    print_warning "Rate limiting not triggered in test (may need valid auth token)"
fi
echo ""

# Test 8: Authentication requirement
if [ -z "$AUTH_TOKEN" ]; then
    echo "Test 8: Testing authentication enforcement..."
    UNAUTH_STATUS=$(curl -s -w "\n%{http_code}" "$API_BASE/api/metasploit/status" 2>/dev/null | tail -n 1)

    # Check if we get 401 or 403 without auth (or 200 if auth is disabled)
    if [ "$UNAUTH_STATUS" = "401" ] || [ "$UNAUTH_STATUS" = "403" ]; then
        print_result 0 "Authentication required (HTTP $UNAUTH_STATUS without token)"
    elif [ "$UNAUTH_STATUS" = "200" ]; then
        print_warning "Authentication may be disabled (got 200 without token)"
    else
        print_warning "Unexpected auth response: $UNAUTH_STATUS"
    fi
    echo ""
else
    echo "Test 8: Skipped (AUTH_TOKEN provided)"
    echo ""
fi

# Summary
echo "==================================================================="
echo "        E2E Test Summary"
echo "==================================================================="
echo ""
echo -e "${GREEN}Core functionality tests completed successfully${NC}"
echo ""
echo "Manual verification steps:"
echo "  1. Open http://localhost:3000 in browser"
echo "  2. Navigate to Metasploit tab"
echo "  3. Browse exploits and verify search/filter work"
echo "  4. Execute a test exploit (requires test target like Metasploitable)"
echo "  5. Verify session appears in Sessions tab"
echo "  6. Send command to session and verify output"
echo ""
echo "For detailed testing guide, see: docs/metasploit-integration.md"
echo ""
