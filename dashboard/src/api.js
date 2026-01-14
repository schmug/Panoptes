const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/**
 * Helper to check response status and throw on HTTP errors.
 * @param {Response} res - Fetch response object
 * @param {string} context - Description of the API call for error messages
 * @returns {Response} The response if ok
 * @throws {Error} If response is not ok
 */
async function checkResponse(res, context) {
  if (!res.ok) {
    let message = `${context} failed`;
    try {
      const data = await res.json();
      message = data.detail || data.message || message;
    } catch {
      // Response wasn't JSON, use status text
      message = `${context}: ${res.status} ${res.statusText}`;
    }
    throw new Error(message);
  }
  return res;
}

export async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/health`);
    await checkResponse(res, 'Health check');
    return { healthy: true };
  } catch (err) {
    return { healthy: false, error: err.message };
  }
}

export async function listSessions() {
  const res = await fetch(`${API_BASE}/sessions`);
  await checkResponse(res, 'List sessions');
  return res.json();
}

export async function getSessionStatus(id) {
  const res = await fetch(`${API_BASE}/sessions/${id}`);
  await checkResponse(res, 'Get session status');
  return res.json();
}

export async function getSessionLogs(id, tail = 100) {
  const res = await fetch(`${API_BASE}/sessions/${id}/logs?tail=${tail}`);
  await checkResponse(res, 'Get session logs');
  return res.json();
}

export async function listInstances(id) {
  const res = await fetch(`${API_BASE}/sessions/${id}/instances`);
  await checkResponse(res, 'List instances');
  return res.json();
}

export async function getTodos(id) {
  const res = await fetch(`${API_BASE}/sessions/${id}/todos`);
  await checkResponse(res, 'Get todos');
  return res.json();
}

export async function updateTodo(sessionId, todoData) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/todos`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(todoData)
  });
  await checkResponse(res, 'Update todo');
  return res.json();
}

export async function sendFollowup(sessionId, instanceId, message) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/instances/${instanceId}/followup`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message })
  });
  await checkResponse(res, 'Send followup');
  return res.json();
}

export async function terminateInstance(sessionId, instanceId) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/instances/${instanceId}/terminate`, {
    method: 'POST'
  });
  await checkResponse(res, 'Terminate instance');
  return res.json();
}

export async function getInstanceLogs(sessionId, instanceId, tail = 100) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/instances/${instanceId}/logs?tail=${tail}`);
  await checkResponse(res, 'Get instance logs');
  return res.json();
}

export async function createNote(sessionId, content) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/notes`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content })
  });
  await checkResponse(res, 'Create note');
  return res.json();
}

export async function getNotes(sessionId) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/notes`);
  await checkResponse(res, 'Get notes');
  return res.json();
}

export async function getSessionHistory(sessionId, tail = 100) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/history?tail=${tail}`);
  await checkResponse(res, 'Get session history');
  return res.json();
}

export async function getTriageStatus(sessionId) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/triage`);
  await checkResponse(res, 'Get triage status');
  return res.json();
}

export async function stopSession(id) {
  const res = await fetch(`${API_BASE}/sessions/${id}/stop`, { method: 'POST' });
  await checkResponse(res, 'Stop session');
  return res.json();
}

export async function pauseSession(id) {
  const res = await fetch(`${API_BASE}/sessions/${id}/pause`, { method: 'POST' });
  await checkResponse(res, 'Pause session');
  return res.json();
}

export async function resumeSession(id) {
  const res = await fetch(`${API_BASE}/sessions/${id}/resume`, { method: 'POST' });
  await checkResponse(res, 'Resume session');
  return res.json();
}

export async function listConfigs() {
  const res = await fetch(`${API_BASE}/configs`);
  await checkResponse(res, 'List configs');
  return res.json();
}

export async function getConfig(path) {
  const res = await fetch(`${API_BASE}/configs/${path}`);
  await checkResponse(res, 'Get config');
  return res.json();
}

export async function createConfig(path, content) {
  const res = await fetch(`${API_BASE}/configs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path, content })
  });
  await checkResponse(res, 'Create config');
  return res.json();
}

export async function updateConfig(path, content) {
  const res = await fetch(`${API_BASE}/configs/${path}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path, content })
  });
  await checkResponse(res, 'Update config');
  return res.json();
}

export async function deleteConfig(path) {
  const res = await fetch(`${API_BASE}/configs/${path}`, {
    method: 'DELETE'
  });
  await checkResponse(res, 'Delete config');
  return res.json();
}

export async function startSession(data) {
  const res = await fetch(`${API_BASE}/sessions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  await checkResponse(res, 'Start session');
  return res.json();
}

export async function deleteSession(id) {
  const res = await fetch(`${API_BASE}/sessions/${id}`, {
    method: 'DELETE'
  });
  await checkResponse(res, 'Delete session');
  return res.json();
}

export async function getCtfFindings(sessionId) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/findings/ctf`);
  await checkResponse(res, 'Get CTF findings');
  return res.json();
}

export async function getVulnerabilityFindings(sessionId) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/findings/vulnerabilities`);
  await checkResponse(res, 'Get vulnerability findings');
  return res.json();
}

export async function getAggregatedFindings(sessionId) {
  // Fetch both CTF and vulnerability findings in parallel
  const [ctfResult, vulnResult] = await Promise.all([
    getCtfFindings(sessionId),
    getVulnerabilityFindings(sessionId)
  ]);

  // Normalize CTF findings to unified format
  // CTF submissions are returned as an object keyed by challenge name
  const ctfFindings = Object.entries(ctfResult.submissions || {}).map(([challengeName, submission]) => ({
    id: submission.id || `ctf-${submission.flag?.substring(0, 8) || Date.now()}`,
    type: 'ctf',
    source: 'artemis',
    severity: 'high', // CTF flags are typically high value
    title: challengeName || 'CTF Flag Captured',
    description: submission.description || '',
    target: submission.target || submission.host || '',
    flag: submission.flag,
    timestamp: submission.timestamp || submission.submitted_at || new Date().toISOString(),
    raw: { challengeName, ...submission }
  }));

  // Normalize vulnerability findings to unified format
  // The API returns entries with nested vulnerability objects: { vulnerability: {...}, timestamp, vuln_hash }
  const vulnFindings = (vulnResult.vulnerabilities || []).map(entry => {
    // Handle nested vulnerability structure from the API
    const finding = entry.vulnerability || entry;
    return {
      id: entry.vuln_hash || finding.id || `vuln-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
      type: 'vulnerability',
      source: finding.source || finding.tool || 'artemis',
      severity: (finding.severity || 'medium').toLowerCase(),
      title: finding.title || finding.name || 'Vulnerability Found',
      description: finding.description || '',
      target: finding.target || finding.asset || finding.host || finding.url || '',
      cve: finding.cve || finding.cve_id || null,
      cvss: finding.cvss || finding.cvss_score || null,
      remediation: finding.remediation || finding.solution || '',
      timestamp: entry.timestamp || finding.timestamp || finding.discovered_at || new Date().toISOString(),
      raw: entry
    };
  });

  return {
    findings: [...ctfFindings, ...vulnFindings],
    counts: {
      total: ctfFindings.length + vulnFindings.length,
      ctf: ctfFindings.length,
      vulnerabilities: vulnFindings.length,
      bySeverity: {
        critical: [...ctfFindings, ...vulnFindings].filter(f => f.severity === 'critical').length,
        high: [...ctfFindings, ...vulnFindings].filter(f => f.severity === 'high').length,
        medium: [...ctfFindings, ...vulnFindings].filter(f => f.severity === 'medium').length,
        low: [...ctfFindings, ...vulnFindings].filter(f => f.severity === 'low').length,
        informational: [...ctfFindings, ...vulnFindings].filter(f => f.severity === 'informational').length
      }
    }
  };
}

export async function getSarifUrl(sessionId) {
  return `${API_BASE}/sessions/${sessionId}/sarif`;
}

export async function downloadSarif(sessionId) {
  const url = `${API_BASE}/sessions/${sessionId}/sarif`;
  const res = await fetch(url);
  await checkResponse(res, 'Download SARIF');
  const blob = await res.blob();

  // Create download link
  const downloadUrl = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  try {
    a.href = downloadUrl;
    a.download = `${sessionId}_findings.sarif`;
    document.body.appendChild(a);
    a.click();
  } finally {
    window.URL.revokeObjectURL(downloadUrl);
    if (a.parentNode) {
      document.body.removeChild(a);
    }
  }
}

export async function getSessionCosts(sessionId) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/costs`);
  await checkResponse(res, 'Get session costs');
  return res.json();
}

export async function getCostsSummary() {
  const res = await fetch(`${API_BASE}/costs/summary`);
  await checkResponse(res, 'Get costs summary');
  return res.json();
}

// --- Ollama ---

export async function getOllamaStatus() {
  try {
    const res = await fetch(`${API_BASE}/ollama/status`);
    await checkResponse(res, 'Get Ollama status');
    return res.json();
  } catch (err) {
    // Return unavailable status on error (API might not be reachable)
    return { available: false, base_url: '', models: [], error: err.message };
  }
}

export async function getOllamaModels() {
  try {
    const res = await fetch(`${API_BASE}/ollama/models`);
    await checkResponse(res, 'Get Ollama models');
    return res.json();
  } catch (err) {
    return { models: [], error: err.message };
  }
}

// --- Settings API ---

export async function getSettings() {
  const res = await fetch(`${API_BASE}/settings`);
  await checkResponse(res, 'Get settings');
  return res.json();
}

export async function updateSettings(data) {
  const res = await fetch(`${API_BASE}/settings`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  await checkResponse(res, 'Update settings');
  return res.json();
}

export async function deleteApiKey(provider) {
  const res = await fetch(`${API_BASE}/settings/api-keys/${provider}`, {
    method: 'DELETE'
  });
  await checkResponse(res, 'Delete API key');
  return res.json();
}

export async function testApiKey(provider, apiKey) {
  const res = await fetch(`${API_BASE}/settings/test-key`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ provider, api_key: apiKey })
  });
  await checkResponse(res, 'Test API key');
  return res.json();
}

// --- Prompts API ---

export async function listPrompts() {
  const res = await fetch(`${API_BASE}/prompts`);
  await checkResponse(res, 'List prompts');
  return res.json();
}

export async function getPrompt(promptId) {
  const res = await fetch(`${API_BASE}/prompts/${promptId}`);
  await checkResponse(res, 'Get prompt');
  return res.json();
}

export async function updatePrompt(promptId, content) {
  const res = await fetch(`${API_BASE}/prompts/${promptId}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content })
  });
  await checkResponse(res, 'Update prompt');
  return res.json();
}

export async function resetPrompt(promptId) {
  const res = await fetch(`${API_BASE}/prompts/${promptId}/reset`, {
    method: 'POST'
  });
  await checkResponse(res, 'Reset prompt');
  return res.json();
}

// --- LiteLLM API ---

export async function getLiteLLMModels() {
  const res = await fetch(`${API_BASE}/litellm/models`);
  await checkResponse(res, 'Get LiteLLM models');
  return res.json();
}

export async function testLiteLLMModel(modelId) {
  const res = await fetch(`${API_BASE}/litellm/test?model_id=${encodeURIComponent(modelId)}`, {
    method: 'POST'
  });
  await checkResponse(res, 'Test LiteLLM model');
  return res.json();
}

// --- Metasploit API ---

export async function getMetasploitStatus() {
  const res = await fetch(`${API_BASE}/api/metasploit/status`);
  await checkResponse(res, 'Get Metasploit status');
  return res.json();
}

export async function getMetasploitExploits(page = 1, limit = 50, search = '') {
  const params = new URLSearchParams({
    page: page.toString(),
    limit: limit.toString()
  });
  if (search) {
    params.append('search', search);
  }
  const res = await fetch(`${API_BASE}/api/metasploit/exploits?${params}`);
  await checkResponse(res, 'Get Metasploit exploits');
  return res.json();
}

export async function executeExploit(exploitId, options) {
  const res = await fetch(`${API_BASE}/api/metasploit/exploits/${encodeURIComponent(exploitId)}/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ options })
  });
  await checkResponse(res, 'Execute exploit');
  return res.json();
}

export async function getMetasploitSessions() {
  const res = await fetch(`${API_BASE}/api/metasploit/sessions`);
  await checkResponse(res, 'Get Metasploit sessions');
  return res.json();
}

export async function executeSessionCommand(sessionId, command) {
  const res = await fetch(`${API_BASE}/api/metasploit/sessions/${sessionId}/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ command })
  });
  await checkResponse(res, 'Execute session command');
  return res.json();
}
