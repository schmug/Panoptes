const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export async function listSessions() {
  const res = await fetch(`${API_BASE}/sessions`);
  return res.json();
}

export async function getSessionStatus(id) {
  const res = await fetch(`${API_BASE}/sessions/${id}`);
  return res.json();
}

export async function getSessionLogs(id, tail = 100) {
  const res = await fetch(`${API_BASE}/sessions/${id}/logs?tail=${tail}`);
  return res.json();
}

export async function listInstances(id) {
  const res = await fetch(`${API_BASE}/sessions/${id}/instances`);
  return res.json();
}

export async function getTodos(id) {
  const res = await fetch(`${API_BASE}/sessions/${id}/todos`);
  return res.json();
}

export async function updateTodo(sessionId, todoData) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/todos`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(todoData)
  });
  return res.json();
}

export async function sendFollowup(sessionId, instanceId, message) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/instances/${instanceId}/followup`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message })
  });
  return res.json();
}

export async function terminateInstance(sessionId, instanceId) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/instances/${instanceId}/terminate`, {
    method: 'POST'
  });
  return res.json();
}

export async function getInstanceLogs(sessionId, instanceId, tail = 100) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/instances/${instanceId}/logs?tail=${tail}`);
  return res.json();
}

export async function createNote(sessionId, content) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/notes`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ content })
  });
  return res.json();
}

export async function getNotes(sessionId) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/notes`);
  return res.json();
}

export async function getSessionHistory(sessionId, tail = 100) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/history?tail=${tail}`);
  return res.json();
}

export async function getTriageStatus(sessionId) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/triage`);
  return res.json();
}

export async function stopSession(id) {
  const res = await fetch(`${API_BASE}/sessions/${id}/stop`, { method: 'POST' });
  return res.json();
}

export async function listConfigs() {
  const res = await fetch(`${API_BASE}/configs`);
  return res.json();
}

export async function getConfig(path) {
  const res = await fetch(`${API_BASE}/configs/${path}`);
  return res.json();
}

export async function createConfig(path, content) {
  const res = await fetch(`${API_BASE}/configs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path, content })
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function updateConfig(path, content) {
  const res = await fetch(`${API_BASE}/configs/${path}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path, content })
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function deleteConfig(path) {
  const res = await fetch(`${API_BASE}/configs/${path}`, {
    method: 'DELETE'
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function startSession(data) {
  const res = await fetch(`${API_BASE}/sessions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Failed to start session');
  }
  return res.json();
}

export async function deleteSession(id) {
  const res = await fetch(`${API_BASE}/sessions/${id}`, {
    method: 'DELETE'
  });
  return res.json();
}
