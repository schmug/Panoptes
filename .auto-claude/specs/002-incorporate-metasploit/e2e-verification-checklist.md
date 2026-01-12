# E2E Verification Checklist for Metasploit Integration

This document provides a step-by-step checklist for performing end-to-end verification of the Metasploit integration.

## Prerequisites

- [ ] Metasploit Framework installed
- [ ] PostgreSQL running
- [ ] `MSF_RPC_PASSWORD` environment variable set
- [ ] Test target available (Metasploitable VM recommended for safe testing)

## Service Startup Verification

### Step 1: Start msfrpcd
```bash
msfrpcd -U msf -P $MSF_RPC_PASSWORD -p 55553 -a 127.0.0.1 -t 600 -f
```

**Verification:**
- [ ] msfrpcd starts without errors
- [ ] Process is running: `pgrep -f msfrpcd`
- [ ] Port 55553 is listening: `netstat -an | grep 55553`

### Step 2: Start Supervisor API
```bash
# In project root
export MSF_RPC_PASSWORD="your_password"
uvicorn supervisor.api.main:app --reload --host 0.0.0.0 --port 8000
```

**Verification:**
- [ ] API starts without errors
- [ ] Health endpoint responds: `curl http://localhost:8000/health`
- [ ] Metasploit module loads without import errors

### Step 3: Start Dashboard
```bash
cd dashboard
npm run dev
```

**Verification:**
- [ ] Dashboard starts on port 3000
- [ ] No build errors in console
- [ ] Can access http://localhost:3000

## API Endpoint Verification

### Status Endpoint
```bash
curl -X GET http://localhost:8000/api/metasploit/status
```

**Expected Response:**
```json
{
  "status": "ok",
  "service": "metasploit",
  "available": true
}
```

**Checklist:**
- [ ] Status code: 200
- [ ] Response includes `"available": true`
- [ ] No errors in supervisor logs

### List Exploits Endpoint
```bash
curl -X GET "http://localhost:8000/api/metasploit/exploits?page=1&limit=10"
```

**Expected Response:**
```json
{
  "exploits": [...],
  "page": 1,
  "limit": 10,
  "total": 2000+
}
```

**Checklist:**
- [ ] Status code: 200
- [ ] Response includes `exploits` array
- [ ] Total count > 0
- [ ] Pagination metadata present

### Search Exploits
```bash
curl -X GET "http://localhost:8000/api/metasploit/exploits?search=vsftpd&limit=10"
```

**Checklist:**
- [ ] Status code: 200
- [ ] Results filtered by search term
- [ ] All returned exploits contain "vsftpd" in name or description

### List Sessions Endpoint
```bash
curl -X GET http://localhost:8000/api/metasploit/sessions
```

**Expected Response:**
```json
{
  "sessions": [...],
  "count": 0
}
```

**Checklist:**
- [ ] Status code: 200
- [ ] Response includes `sessions` array
- [ ] Response includes `count` field

## Web UI Verification

### Navigate to Metasploit Panel
1. Open http://localhost:3000
2. Click on Metasploit tab

**Checklist:**
- [ ] Metasploit tab appears in navigation
- [ ] Panel loads without errors
- [ ] No console errors in browser DevTools
- [ ] Overview tab shows connection status

### Overview Tab
**Checklist:**
- [ ] Status indicator shows connected (green) or disconnected (red)
- [ ] Service name displayed: "Metasploit Framework"
- [ ] Statistics displayed (if connected)
- [ ] Refresh button works

### Exploits Tab - Browse and Search

**Initial Load:**
- [ ] Exploits table displays
- [ ] Columns: Name, Description, Rank, Actions
- [ ] Search box present
- [ ] Rank filter dropdown present
- [ ] Pagination controls present (Previous/Next)
- [ ] Results count displayed (e.g., "Showing 10 of 2000 exploits")

**Search Functionality:**
1. Type "vsftpd" in search box
2. Observe results filter in real-time

**Checklist:**
- [ ] Results update as you type
- [ ] Only exploits matching "vsftpd" shown
- [ ] Results count updates
- [ ] Pagination resets to page 1

**Filter Functionality:**
1. Select "Excellent" from rank dropdown
2. Observe results filter

**Checklist:**
- [ ] Only excellent-ranked exploits shown
- [ ] Results count updates
- [ ] Can clear filter and see all ranks

**Pagination:**
1. Click "Next" button
2. Observe page change

**Checklist:**
- [ ] Page number increments
- [ ] Different exploits displayed
- [ ] "Previous" button becomes enabled
- [ ] Can navigate back and forth

### Exploits Tab - Execute Exploit

**Test Scenario: Safe exploit with Metasploitable**

1. Search for: "vsftpd"
2. Find: `exploit/unix/ftp/vsftpd_234_backdoor`
3. Click "Run" button
4. Fill in modal form:
   - RHOST: `<Metasploitable IP>`
5. Click "Execute"

**Checklist:**
- [ ] Modal opens with exploit configuration
- [ ] Required options marked (RHOST)
- [ ] Optional options visible
- [ ] Validation prevents empty RHOST
- [ ] Submit button triggers execution
- [ ] Loading indicator shows during execution
- [ ] Success message appears (if target vulnerable)
- [ ] Session ID displayed in success message
- [ ] OR error message displayed with details (if failed)
- [ ] Modal can be closed

**Expected Success Response:**
```
Success! Session created with ID: 1
```

**Expected Failure Response (if target not vulnerable):**
```
Exploit failed: Connection refused / Target not vulnerable
```

### Sessions Tab - View Sessions

**After Successful Exploit:**
1. Click "Sessions" tab
2. Observe session list

**Checklist:**
- [ ] Session appears in list
- [ ] Session ID matches from exploit execution
- [ ] Target IP displayed correctly
- [ ] Session type shown (e.g., "shell", "meterpreter")
- [ ] Status indicator is green (active)
- [ ] Session is selectable (click to select)

### Sessions Tab - Send Commands

**With Active Session Selected:**
1. Click on session to select it
2. Type command: `whoami`
3. Click "Send"
4. Observe output

**Checklist:**
- [ ] Selected session highlighted
- [ ] Command input field enabled
- [ ] Command appears in terminal (green text)
- [ ] Output appears below command (white text)
- [ ] Terminal auto-scrolls to bottom
- [ ] Can send multiple commands
- [ ] Command history displayed correctly

**Test Additional Commands:**
1. `pwd` - Show current directory
2. `ls -la` - List files
3. `uname -a` - Show system info

**Checklist:**
- [ ] Each command executes successfully
- [ ] Output is readable and formatted correctly
- [ ] No garbled text or encoding issues
- [ ] Error messages appear in red (if command fails)

### Sessions Tab - Error Handling

**Test Invalid Command:**
1. Type: `invalidcommand123`
2. Click "Send"

**Checklist:**
- [ ] Error message displayed in red
- [ ] Does not crash the UI
- [ ] Can continue sending other commands

**Test Session Not Selected:**
1. Clear session selection (if possible)
2. Try to send command

**Checklist:**
- [ ] UI prevents sending without selection
- [ ] Helpful message: "Select a session first"

## Security Verification

### Authentication Enforcement

**Test Without Auth Token:**
```bash
curl -X GET http://localhost:8000/api/metasploit/status
```

**Checklist:**
- [ ] Status code: 401 Unauthorized
- [ ] Error message indicates auth required

### Input Validation

**Test Empty Options:**
```bash
curl -X POST http://localhost:8000/api/metasploit/exploits/exploit%2Ftest%2Fexploit/execute \
  -H "Content-Type: application/json" \
  -d '{}'
```

**Checklist:**
- [ ] Status code: 400 or 422
- [ ] Error message indicates validation failure

**Test Missing RHOST:**
```bash
curl -X POST http://localhost:8000/api/metasploit/exploits/exploit%2Ftest%2Fexploit/execute \
  -H "Content-Type: application/json" \
  -d '{"options": {"LHOST": "127.0.0.1"}}'
```

**Checklist:**
- [ ] Status code: 400
- [ ] Error message: "RHOST or RHOSTS required"

**Test Path Traversal:**
```bash
curl -X POST http://localhost:8000/api/metasploit/exploits/../../../etc/passwd/execute \
  -H "Content-Type: application/json" \
  -d '{"options": {"RHOST": "127.0.0.1"}}'
```

**Checklist:**
- [ ] Status code: 400
- [ ] Request rejected (path traversal prevented)

### Rate Limiting

**Test Multiple Rapid Requests:**
```bash
for i in {1..15}; do
  curl -X POST http://localhost:8000/api/metasploit/exploits/exploit%2Ftest/execute \
    -H "Content-Type: application/json" \
    -d '{"options": {"RHOST": "127.0.0.1"}}' &
done
wait
```

**Checklist:**
- [ ] After 10 requests, receive 429 status
- [ ] Response includes `Retry-After` header
- [ ] Rate limit resets after 60 seconds

### Output Sanitization

**Test XSS Prevention (if session output contains HTML/JS):**

**Checklist:**
- [ ] HTML tags escaped in output display
- [ ] JavaScript not executed
- [ ] Content displayed as plain text

## Integration Testing

### Full Workflow Test

**Complete E2E Flow:**

1. **Setup:**
   - [ ] All services running
   - [ ] Metasploitable VM running
   - [ ] Network connectivity verified

2. **Browse:**
   - [ ] Navigate to /metasploit
   - [ ] Search for "vsftpd"
   - [ ] Find vsftpd_234_backdoor exploit

3. **Execute:**
   - [ ] Click "Run" on exploit
   - [ ] Configure RHOST with Metasploitable IP
   - [ ] Execute exploit
   - [ ] Verify success message with session ID

4. **Verify Session:**
   - [ ] Switch to Sessions tab
   - [ ] Verify session appears in list
   - [ ] Session shows correct target IP
   - [ ] Session status is active (green)

5. **Interact:**
   - [ ] Click session to select
   - [ ] Send command: `whoami`
   - [ ] Verify output shows username (e.g., "root")
   - [ ] Send command: `pwd`
   - [ ] Verify output shows directory path
   - [ ] Send command: `ls`
   - [ ] Verify output shows file listing

6. **Cleanup:**
   - [ ] Session remains active
   - [ ] Can refresh and see same session
   - [ ] No memory leaks or performance issues

## Error Handling Verification

### msfrpcd Not Running

**Test Scenario:**
1. Stop msfrpcd: `pkill msfrpcd`
2. Refresh Metasploit panel

**Checklist:**
- [ ] Status shows disconnected (red)
- [ ] Error message: "Metasploit service unavailable"
- [ ] Exploits tab shows friendly error
- [ ] Sessions tab shows friendly error
- [ ] No crashes or infinite loading states

### Network Timeout

**Test Scenario:**
1. Execute exploit with unreachable target (e.g., 192.0.2.1)

**Checklist:**
- [ ] Timeout after reasonable duration (< 5 min)
- [ ] Error message: "Connection timeout"
- [ ] UI remains responsive
- [ ] Can execute other exploits

### Invalid Session ID

**Test Scenario:**
```bash
curl -X POST http://localhost:8000/api/metasploit/sessions/999/execute \
  -H "Content-Type: application/json" \
  -d '{"command": "pwd"}'
```

**Checklist:**
- [ ] Status code: 404
- [ ] Error message: "Session not found"

## Performance Verification

### Large Exploit List

**Test Scenario:**
1. Load Exploits tab (2000+ exploits)

**Checklist:**
- [ ] Page loads in < 3 seconds
- [ ] Pagination prevents loading all exploits
- [ ] Search is responsive
- [ ] No UI lag or freezing

### Multiple Sessions

**Test Scenario (if possible):**
1. Create 3-5 active sessions

**Checklist:**
- [ ] All sessions listed correctly
- [ ] Can switch between sessions
- [ ] Command execution doesn't affect other sessions
- [ ] No performance degradation

## Test Results Summary

### Pass/Fail Criteria

**MUST PASS (Blocking):**
- [ ] All API endpoints return expected responses
- [ ] Web UI loads without console errors
- [ ] Can browse exploits with search/filter
- [ ] Can view sessions list
- [ ] Authentication enforced on all endpoints
- [ ] Input validation prevents injection attacks
- [ ] Rate limiting active

**SHOULD PASS (Non-blocking but investigate if fail):**
- [ ] Can execute exploit and create session
- [ ] Can send commands to active session
- [ ] Real-time output streaming works
- [ ] Error states handled gracefully

**OPTIONAL (Requires specific setup):**
- [ ] WebSocket streaming tested
- [ ] Multiple concurrent sessions
- [ ] Long-running exploit execution

## Sign-off

**Tested By:** _________________

**Date:** _________________

**Environment:**
- OS: _________________
- Metasploit Version: _________________
- Browser: _________________
- Python Version: _________________

**Overall Status:** ⬜ PASS  ⬜ FAIL  ⬜ PASS WITH ISSUES

**Notes:**
