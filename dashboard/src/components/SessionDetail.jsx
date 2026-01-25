import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Terminal, List, Activity, MessageSquare, Play, StopCircle, RefreshCw, ChevronRight, ChevronDown, CheckCircle2, FileText, History, Clock, ShieldAlert, Download, DollarSign, Shield, LayoutDashboard, Layers } from 'lucide-react';
import * as api from '../api';
import FindingsPanel from './FindingsPanel';
import FindingsTab from './findings';
import LogPanel from './LogPanel';
import AggregatedFindingsPanel from './AggregatedFindingsPanel';

/**
 * Displays a single TODO item with expandable subtasks and status toggling.
 * @param {Object} props - Component props
 * @param {Object} props.item - Todo item data with id, description, status, subtasks, depth, and priority
 * @param {string} props.sessionId - Session identifier
 * @param {Function} props.onUpdate - Callback to refresh parent data after status changes
 * @param {boolean} props.expanded - Whether subtasks are expanded
 * @param {Function} props.onToggleExpand - Callback to toggle expand state
 * @returns {JSX.Element} Rendered todo item with optional nested subtasks
 */
const TodoItem = ({ item, sessionId, onUpdate, expanded, onToggleExpand }) => {
  const hasSubtasks = item.subtasks && item.subtasks.length > 0;

  /**
   * Toggles todo item status between completed and pending.
   * @returns {Promise<void>}
   */
  const toggleStatus = async () => {
    const newStatus = item.status === 'completed' ? 'pending' : 'complete';
    try {
        await api.updateTodo(sessionId, {
            action: newStatus,
            item_id: item.id
        });
        onUpdate();
    } catch (err) {
        console.error("Failed to update todo", err);
    }
  };

  return (
    <div className="todo-item">
      <div className="todo-row" style={{ paddingLeft: `${item.depth * 20 || 0}px` }}>
        {hasSubtasks ? (
          <button onClick={() => onToggleExpand(item.id)} className="expand-btn">
            {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
          </button>
        ) : <div className="spacer" />}

        <button className={`status-icon ${item.status}`} onClick={toggleStatus}>
          {item.status === 'completed' ? <CheckCircle2 size={16} /> : <div className="circle" />}
        </button>

        <div className="todo-text">
          <span className="description">{item.description}</span>
          {item.priority === 'high' && <span className="priority high">High</span>}
        </div>
      </div>
      <style jsx>{`
        .todo-item { margin-bottom: 4px; }
        .todo-row {
          display: flex; align-items: center; gap: 8px; padding: 6px 0;
          border-radius: 4px; transition: background 0.2s;
        }
        .todo-row:hover { background: rgba(255,255,255,0.03); }
        .expand-btn { color: var(--text-muted); padding: 2px; }
        .spacer { width: 18px; }
        .status-icon.completed { color: var(--success); }
        .status-icon.pending .circle { width: 14px; height: 14px; border: 2px solid var(--text-muted); border-radius: 50%; margin: 1px; }
        .todo-text { flex: 1; display: flex; align-items: center; gap: 8px; }
        .description { font-size: 0.9rem; }
        .priority.high { font-size: 0.65rem; background: rgba(239,68,68,0.1); color: var(--error); padding: 1px 6px; border-radius: 99px; text-transform: uppercase; font-weight: 700; }
      `}</style>
    </div>
  );
};

/**
 * Card component displaying a Codex instance with logs, followup controls, and termination.
 * @param {Object} props - Component props
 * @param {Object} props.instance - Instance data with instance_id, status, task_description, and duration_minutes
 * @param {string} props.sessionId - Session identifier
 * @param {Function} props.onUpdate - Callback to refresh parent data after instance operations
 * @returns {JSX.Element} Rendered instance card with interactive controls
 */
const InstanceCard = ({ instance, sessionId, onUpdate }) => {
  const [followup, setFollowup] = useState('');
  const [showFollowup, setShowFollowup] = useState(false);
  const [showLogs, setShowLogs] = useState(false);
  const [logs, setLogs] = useState('');
  const [loadingLogs, setLoadingLogs] = useState(false);

  /**
   * Fetches and updates instance logs from the API.
   * @returns {Promise<void>}
   */
  const fetchLogs = useCallback(async () => {
    setLoadingLogs(true);
    try {
      const data = await api.getInstanceLogs(sessionId, instance.instance_id);
      setLogs(data.logs);
    } catch (err) {
      console.error("Failed to fetch instance logs", err);
    } finally {
      setLoadingLogs(false);
    }
  }, [sessionId, instance.instance_id]);

  useEffect(() => {
    if (showLogs) {
      void fetchLogs();
    }
  }, [showLogs, fetchLogs]);

  /**
   * Sends a followup message to the instance and refreshes parent data.
   * @returns {Promise<void>}
   */
  const handleFollowup = async () => {
    if (!followup.trim()) return;
    try {
        await api.sendFollowup(sessionId, instance.instance_id, followup);
        setFollowup('');
        setShowFollowup(false);
        onUpdate();
    } catch (err) {
        console.error("Followup failed", err);
    }
  };

  /**
   * Terminates the instance after user confirmation.
   * @returns {Promise<void>}
   */
  const handleTerminate = async () => {
    if (!confirm(`Terminate instance ${instance.instance_id}?`)) return;
    try {
        await api.terminateInstance(sessionId, instance.instance_id);
        onUpdate();
    } catch (err) {
        console.error("Termination failed", err);
    }
  };

  return (
    <div className="instance-card card">
      <div className="instance-header">
        <span className={`status-dot ${instance.status}`} />
        <span className="instance-id">{instance.instance_id}</span>
        <div className="flex-spacer" />
        <button className="btn-icon danger" onClick={handleTerminate} title="Terminate">
            <StopCircle size={14} />
        </button>
      </div>
      <div className="instance-task">{instance.task_description}</div>
      
      {showLogs && (
          <div className="instance-logs card">
              <div className="logs-header">
                  <span>Instance Logs</span>
                  <button className="btn-text" onClick={() => setShowLogs(false)}>Close</button>
              </div>
              <pre>{loadingLogs ? 'Loading...' : (logs || 'No logs found')}</pre>
          </div>
      )}

      {showFollowup ? (
          <div className="followup-input">
              <input 
                type="text" 
                value={followup} 
                onChange={(e) => setFollowup(e.target.value)}
                placeholder="Message..."
                onKeyDown={(e) => e.key === 'Enter' && handleFollowup()}
              />
              <button onClick={handleFollowup}>Send</button>
              <button onClick={() => setShowFollowup(false)}>Cancel</button>
          </div>
      ) : (
          <div className="instance-footer">
            <span className="instance-time">Duration: {instance.duration_minutes}m</span>
            <div className="footer-actions">
                <button className={`btn-icon ${showLogs ? 'active' : ''}`} onClick={() => setShowLogs(!showLogs)} title="View Logs">
                    <Terminal size={14} />
                </button>
                <button className="btn-icon" onClick={() => setShowFollowup(true)} title="Send Followup">
                    <MessageSquare size={14} />
                </button>
            </div>
          </div>
      )}
      <style jsx>{`
        .instance-header { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
        .flex-spacer { flex: 1; }
        .status-dot { width: 8px; height: 8px; border-radius: 50%; }
        .status-dot.running { background: var(--success); box-shadow: 0 0 8px var(--success); }
        .status-dot.waiting_for_followup { background: var(--warning); }
        .instance-id { font-size: 0.8rem; font-weight: 700; font-family: monospace; }
        .instance-task { font-size: 0.85rem; color: var(--text-secondary); margin-bottom: 12px; line-height: 1.4; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
        .instance-footer { display: flex; justify-content: space-between; align-items: center; }
        .footer-actions { display: flex; gap: 8px; }
        .instance-time { font-size: 0.75rem; color: var(--text-muted); }
        .followup-input { display: flex; gap: 4px; }
        .followup-input input { flex: 1; background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 4px; padding: 2px 6px; font-size: 0.8rem; color: var(--text-primary); }
        .followup-input button { font-size: 0.75rem; padding: 2px 6px; border-radius: 4px; background: var(--accent-primary); color: white; }
        .instance-logs { margin-top: 8px; background: #000; border: 1px solid #222; padding: 8px; border-radius: 4px; }
        .logs-header { display: flex; justify-content: space-between; font-size: 0.7rem; color: var(--text-muted); margin-bottom: 4px; }
        .instance-logs pre { font-size: 0.7rem; color: #aaa; overflow-x: auto; max-height: 150px; margin: 0; }
        .danger { color: var(--error); }
        .btn-icon.active { color: var(--accent-primary); }
        .btn-text { background: none; border: none; color: var(--accent-primary); font-size: 0.7rem; cursor: pointer; }
      `}</style>
    </div>
  );
};

/**
 * Panel for viewing and creating supervisor notes for a session.
 * @param {Object} props - Component props
 * @param {string} props.sessionId - Session identifier
 * @returns {JSX.Element} Rendered notes panel with note list and input form
 */
const NotesPanel = ({ sessionId }) => {
  const [notes, setNotes] = useState([]);
  const [newNote, setNewNote] = useState('');
  const [error, setError] = useState(null);

  /**
   * Fetches and updates notes from the API.
   * @returns {Promise<void>}
   */
  const fetchNotes = useCallback(async () => {
    try {
      setError(null);
      const data = await api.getNotes(sessionId);
      setNotes(data.notes || []);
    } catch (err) {
      console.error("Failed to fetch notes", err);
      setError("Failed to load notes");
    }
  }, [sessionId]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void fetchNotes();
    }, 0);
    return () => clearTimeout(timer);
  }, [fetchNotes]);

  /**
   * Creates a new note and refreshes the notes list.
   * @returns {Promise<void>}
   */
  const handleAddNote = async () => {
    if (!newNote.trim()) return;
    try {
        setError(null);
        await api.createNote(sessionId, newNote);
        setNewNote('');
        await fetchNotes();
    } catch (err) {
        console.error("Failed to add note", err);
        setError("Failed to add note");
    }
  };

  return (
    <div className="notes-panel">
      <div className="section-header">
        <FileText size={18} />
        <h3>Supervisor Notes</h3>
      </div>
      {error && (
        <div className="error-message">
          {error}
          <button className="btn-text" onClick={fetchNotes}>Retry</button>
        </div>
      )}
      <div className="notes-list card">
        {notes.map((note, i) => (
          <div key={i} className="note-item">
            <div className="note-content">{note.content}</div>
          </div>
        ))}
        {notes.length === 0 && !error && <div className="empty-state">No notes yet</div>}
      </div>
      <div className="note-input">
        <textarea 
          placeholder="New note..." 
          value={newNote} 
          onChange={(e) => setNewNote(e.target.value)}
        />
        <button className="btn btn-primary btn-sm" onClick={handleAddNote}>Add Note</button>
      </div>
      <style jsx>{`
        .notes-list { max-height: 200px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; margin-bottom: 12px; }
        .note-item { padding: 8px; background: rgba(255,255,255,0.03); border-radius: 4px; font-size: 0.85rem; }
        .note-input { display: flex; flex-direction: column; gap: 8px; }
        .note-input textarea { background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 4px; padding: 8px; font-size: 0.85rem; color: var(--text-primary); resize: vertical; min-height: 60px; }
        .error-message { display: flex; align-items: center; justify-content: space-between; padding: 8px 12px; margin-bottom: 12px; background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.3); border-radius: 4px; color: var(--error); font-size: 0.85rem; }
        .error-message .btn-text { background: none; border: none; color: var(--error); font-size: 0.75rem; cursor: pointer; text-decoration: underline; }
      `}</style>
    </div>
  );
};

/**
 * Panel displaying the internal conversation history with expandable view.
 * @param {Object} props - Component props
 * @param {string} props.sessionId - Session identifier
 * @returns {JSX.Element} Rendered history panel with auto-refreshing content
 */
const HistoryPanel = ({ sessionId }) => {
  const [history, setHistory] = useState('');
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    const fetchHistory = async () => {
      try {
        const data = await api.getSessionHistory(sessionId, expanded ? 500 : 50);
        setHistory(data.history || '');
      } catch (err) {
        console.error("Failed to fetch history", err);
      }
    };
    const timer = setTimeout(() => {
      void fetchHistory();
    }, 0);
    const interval = setInterval(fetchHistory, 10000);
    return () => {
      clearTimeout(timer);
      clearInterval(interval);
    };
  }, [sessionId, expanded]);

  return (
    <div className="history-panel section">
      <div className="section-header">
        <History size={18} />
        <h3>Internal Conversation</h3>
        <button className="btn-text btn-sm" onClick={() => setExpanded(!expanded)}>
            {expanded ? 'Show Less' : 'Show More'}
        </button>
      </div>
      <div className="history-content card">
        <pre>{history || 'No history available'}</pre>
      </div>
      <style jsx>{`
        .history-content { padding: 12px; max-height: ${expanded ? '800px' : '200px'}; overflow-y: auto; background: #080808; border: 1px solid #1a1a1a; }
        .history-content pre { font-family: monospace; font-size: 0.8rem; color: #aaa; white-space: pre-wrap; margin: 0; }
        .btn-text { background: none; border: none; color: var(--accent-primary); font-size: 0.75rem; cursor: pointer; margin-left: auto; }
      `}</style>
    </div>
  );
};

/**
 * Panel showing session cost breakdown by source and model with auto-refresh.
 * @param {Object} props - Component props
 * @param {string} props.sessionId - Session identifier
 * @returns {JSX.Element} Rendered cost panel with total costs and optional detailed breakdown
 */
const CostPanel = ({ sessionId }) => {
  const [costs, setCosts] = useState(null);
  const [error, setError] = useState(null);
  const [expanded, setExpanded] = useState(false);

  /**
   * Fetches and updates session costs from the API.
   * @returns {Promise<void>}
   */
  const fetchCosts = useCallback(async () => {
    try {
      setError(null);
      const data = await api.getSessionCosts(sessionId);
      setCosts(data);
    } catch (err) {
      console.error("Failed to fetch costs", err);
      setError("Failed to load costs");
    }
  }, [sessionId]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void fetchCosts();
    }, 0);
    const interval = setInterval(fetchCosts, 15000);
    return () => {
      clearTimeout(timer);
      clearInterval(interval);
    };
  }, [fetchCosts]);

  if (error) {
    return (
      <div className="section">
        <div className="section-header">
          <DollarSign size={18} />
          <h3>Cost Breakdown</h3>
        </div>
        <div className="error-message card">
          {error}
          <button className="btn-text" onClick={fetchCosts}>Retry</button>
        </div>
      </div>
    );
  }

  if (!costs) {
    return (
      <div className="section">
        <div className="section-header">
          <DollarSign size={18} />
          <h3>Cost Breakdown</h3>
        </div>
        <div className="card">Loading...</div>
      </div>
    );
  }

  const costsBySource = costs.costs_by_source || {};
  const costsByModel = costs.costs_by_model || {};

  return (
    <div className="cost-panel section">
      <div className="section-header">
        <DollarSign size={18} />
        <h3>Cost Breakdown</h3>
        {Object.keys(costsBySource).length > 0 && (
          <button className="btn-text btn-sm" onClick={() => setExpanded(!expanded)}>
            {expanded ? 'Less' : 'More'}
          </button>
        )}
      </div>
      <div className="cost-content card">
        <div className="cost-total">
          <span className="cost-label">Total Cost</span>
          <span className="cost-value">{costs.total_cost_formatted || '$0.00'}</span>
        </div>
        <div className="cost-tokens">
          <span className="cost-label">Total Tokens</span>
          <span className="cost-value">{costs.total_tokens_formatted || '0'}</span>
        </div>
        <div className="cost-calls">
          <span className="cost-label">API Calls</span>
          <span className="cost-value">{costs.call_count || 0}</span>
        </div>

        {expanded && (
          <>
            {Object.keys(costsBySource).length > 0 && (
              <div className="cost-breakdown">
                <div className="breakdown-header">By Source</div>
                {Object.entries(costsBySource).map(([source, cost]) => (
                  <div key={source} className="breakdown-row">
                    <span className="breakdown-label">{source}</span>
                    <span className="breakdown-value">${cost.toFixed(4)}</span>
                  </div>
                ))}
              </div>
            )}

            {Object.keys(costsByModel).length > 0 && (
              <div className="cost-breakdown">
                <div className="breakdown-header">By Model</div>
                {Object.entries(costsByModel).map(([model, cost]) => (
                  <div key={model} className="breakdown-row">
                    <span className="breakdown-label">{model}</span>
                    <span className="breakdown-value">${cost.toFixed(4)}</span>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </div>
      <style jsx>{`
        .cost-content { padding: 1rem; }
        .cost-total, .cost-tokens, .cost-calls {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 8px;
        }
        .cost-label { font-size: 0.85rem; color: var(--text-secondary); }
        .cost-value { font-size: 1rem; font-weight: 600; color: var(--text-primary); }
        .cost-total .cost-value { font-size: 1.25rem; color: var(--success); }
        .cost-breakdown { margin-top: 1rem; padding-top: 1rem; border-top: 1px solid var(--border-color); }
        .breakdown-header { font-size: 0.75rem; font-weight: 600; text-transform: uppercase; color: var(--text-muted); margin-bottom: 8px; }
        .breakdown-row { display: flex; justify-content: space-between; font-size: 0.8rem; margin-bottom: 4px; }
        .breakdown-label { color: var(--text-secondary); }
        .breakdown-value { color: var(--text-primary); font-family: monospace; }
        .btn-text { background: none; border: none; color: var(--accent-primary); font-size: 0.75rem; cursor: pointer; margin-left: auto; }
        .error-message { padding: 1rem; color: var(--error); display: flex; align-items: center; justify-content: space-between; }
      `}</style>
    </div>
  );
};

/**
 * Main session detail view with tabs for overview and findings.
 * Displays logs, instances, todos, notes, costs, triage status, and findings.
 * Auto-refreshes data every 5 seconds.
 * @param {Object} props - Component props
 * @param {string} props.sessionId - Session identifier to display details for
 * @returns {JSX.Element} Rendered session detail page with tabbed navigation
 */
const SessionDetail = ({ sessionId }) => {
  const [activeView, setActiveView] = useState('overview');
  const [instances, setInstances] = useState([]);
  const [todos, setTodos] = useState([]);
  const [status, setStatus] = useState(null);
  const [triage, setTriage] = useState(null);
  const [findingsCount, setFindingsCount] = useState({ ctf: 0, vulns: 0 });
  const [findingsPanelView, setFindingsPanelView] = useState('aggregated');
  const [expandedTodos, setExpandedTodos] = useState({});
  const isMountedRef = useRef(true);

  /**
   * Fetches all session data including instances, todos, status, triage, and findings.
   * @returns {Promise<void>}
   */
  const fetchData = useCallback(async () => {
    try {
      const [inst, todo, stat, tri, ctfData, vulnData] = await Promise.all([
        api.listInstances(sessionId),
        api.getTodos(sessionId),
        api.getSessionStatus(sessionId),
        api.getTriageStatus(sessionId),
        api.getCtfFindings(sessionId),
        api.getVulnerabilityFindings(sessionId)
      ]);
      if (isMountedRef.current) {
        // Null check before Object.values to handle API errors gracefully
        setInstances(inst ? Object.values(inst) : []);
        const todosData = todo || [];
        setTodos(todosData);

        // Initialize all todos as expanded by default
        setExpandedTodos(prevExpanded => {
          const newExpanded = { ...prevExpanded };
          const initExpanded = (items) => {
            items.forEach(item => {
              if (!(item.id in newExpanded)) {
                newExpanded[item.id] = true;
              }
              if (item.subtasks && item.subtasks.length > 0) {
                initExpanded(item.subtasks);
              }
            });
          };
          initExpanded(todosData);
          return newExpanded;
        });

        setStatus(stat);
        setTriage(tri);
        setFindingsCount({
          ctf: Object.keys(ctfData?.submissions || {}).length,
          vulns: (vulnData?.vulnerabilities || []).length
        });
      }
    } catch (err) {
      if (isMountedRef.current) {
        console.error("Data fetch failed", err);
      }
    }
  }, [sessionId]);

  useEffect(() => {
    isMountedRef.current = true;
    const timer = setTimeout(() => {
      void fetchData();
    }, 0);
    const interval = setInterval(fetchData, 5000);
    return () => {
      isMountedRef.current = false;
      clearTimeout(timer);
      clearInterval(interval);
    };
  }, [fetchData]);

  const toggleTodoExpand = useCallback((todoId) => {
    setExpandedTodos(prev => ({
      ...prev,
      [todoId]: !prev[todoId]
    }));
  }, []);

  const flattenTodos = useCallback((items, depth = 0) => {
    const recurse = (currentItems, currentDepth) => {
      const result = [];
      currentItems.forEach(item => {
        const itemWithDepth = { ...item, depth: currentDepth };
        result.push(itemWithDepth);

        if (item.subtasks && item.subtasks.length > 0 && expandedTodos[item.id]) {
          result.push(...recurse(item.subtasks, currentDepth + 1));
        }
      });
      return result;
    };
    return recurse(items, depth);
  }, [expandedTodos]);

  const flatTodos = flattenTodos(todos);

  const totalFindings = findingsCount.ctf + findingsCount.vulns;

  return (
    <div className="session-detail">
      {status?.working_hours && !status.working_hours.in_working_hours && (
        <div className="sleeping-banner card glass">
            <Clock size={24} className="animate-pulse" />
            <div className="banner-content">
                <div className="banner-title">Panoptes is Sleeping</div>
                <div className="banner-subtitle">
                    Outside working hours ({status.working_hours.config}).
                    Next working time: <strong>{status.working_hours.next_working_time}</strong>
                </div>
            </div>
            <style jsx>{`
                .sleeping-banner {
                    display: flex;
                    align-items: center;
                    gap: 1.5rem;
                    padding: 1.5rem 2rem;
                    background: rgba(59, 130, 246, 0.1);
                    border: 1px solid rgba(59, 130, 246, 0.3);
                    margin-bottom: 2rem;
                    color: var(--accent-primary);
                }
                .animate-pulse { animation: pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite; }
                @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .5; } }
                .banner-title { font-weight: 700; font-size: 1.1rem; }
                .banner-subtitle { font-size: 0.9rem; opacity: 0.8; margin-top: 4px; }
            `}</style>
        </div>
      )}

      <div className="main-tabs">
        <button
          className={`main-tab ${activeView === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveView('overview')}
        >
          <LayoutDashboard size={18} />
          <span>Overview</span>
        </button>
        <button
          className={`main-tab ${activeView === 'findings' ? 'active' : ''}`}
          onClick={() => setActiveView('findings')}
        >
          <Shield size={18} />
          <span>Findings</span>
          {totalFindings > 0 && (
            <span className="tab-badge">{totalFindings}</span>
          )}
        </button>
        <style jsx>{`
          .main-tabs {
            display: flex;
            gap: 0.5rem;
            margin-bottom: 1.5rem;
            padding-bottom: 1rem;
            border-bottom: 1px solid var(--border-color);
          }
          .main-tab {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.75rem 1.5rem;
            background: transparent;
            border: 1px solid transparent;
            border-radius: var(--radius-sm);
            color: var(--text-muted);
            font-size: 0.95rem;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
          }
          .main-tab:hover {
            color: var(--text-primary);
            background: rgba(255, 255, 255, 0.05);
          }
          .main-tab.active {
            color: var(--text-primary);
            background: var(--bg-tertiary);
            border-color: var(--border-color);
          }
          .tab-badge {
            background: var(--accent-primary);
            color: white;
            font-size: 0.7rem;
            font-weight: 700;
            padding: 2px 8px;
            border-radius: 99px;
            margin-left: 0.25rem;
          }
        `}</style>
      </div>

      {activeView === 'findings' ? (
        <FindingsTab sessionId={sessionId} />
      ) : (
      <div className="detail-grid">
        <div className="main-column">
          <LogPanel sessionId={sessionId} />
          
          <div className="section">
            <div className="section-header">
              <Activity size={18} />
              <h3>Codex Instances</h3>
            </div>
            <div className="instance-grid">
              {instances.map(inst => <InstanceCard key={inst.instance_id} instance={inst} sessionId={sessionId} onUpdate={fetchData} />)}
              {instances.length === 0 && <div className="empty-state">No active instances</div>}
            </div>
          </div>

          <HistoryPanel sessionId={sessionId} />
        </div>

        <div className="side-column">
          <div className="section">
            <div className="section-header">
              <List size={18} />
              <h3>TODO List</h3>
            </div>
            <div className="todo-container glass">
              {flatTodos.map(todo => (
                <TodoItem
                  key={todo.id}
                  item={todo}
                  sessionId={sessionId}
                  onUpdate={fetchData}
                  expanded={expandedTodos[todo.id]}
                  onToggleExpand={toggleTodoExpand}
                />
              ))}
              {todos.length === 0 && <div className="empty-state">No todos generated</div>}
            </div>
          </div>

          <NotesPanel sessionId={sessionId} />

          <CostPanel sessionId={sessionId} />

          <div className="section findings-section">
            <div className="section-header">
              <Shield size={18} />
              <h3>Findings</h3>
              <div className="findings-view-toggle">
                <button
                  className={`toggle-btn ${findingsPanelView === 'aggregated' ? 'active' : ''}`}
                  onClick={() => setFindingsPanelView('aggregated')}
                  title="View aggregated findings with filters"
                >
                  <Layers size={14} />
                  <span>Aggregated</span>
                </button>
                <button
                  className={`toggle-btn ${findingsPanelView === 'summary' ? 'active' : ''}`}
                  onClick={() => setFindingsPanelView('summary')}
                  title="View findings summary"
                >
                  <Shield size={14} />
                  <span>Summary</span>
                </button>
              </div>
            </div>
            {findingsPanelView === 'aggregated' ? (
              <AggregatedFindingsPanel sessionId={sessionId} />
            ) : (
              <FindingsPanel sessionId={sessionId} />
            )}
          </div>

          {triage && triage.total_triagers > 0 && (
            <div className="section">
                <div className="section-header">
                    <ShieldAlert size={18} />
                    <h3>Triage Status</h3>
                </div>
                <div className="status-info card triage">
                     <div className="info-row">
                        <span>Total Reports</span>
                        <span>{triage.total_triagers}</span>
                     </div>
                     <div className="info-row">
                        <span>Active Triage</span>
                        <span className="text-warning">{triage.running_count}</span>
                     </div>
                     <div className="info-row">
                        <span>Completed</span>
                        <span className="text-success">{triage.completed_count}</span>
                     </div>
                </div>
            </div>
          )}

          {status && (
            <div className="section">
               <div className="section-header">
                <Clock size={18} />
                <h3>Session Status</h3>
              </div>
              <div className="status-info card">
                  <div className="info-row">
                     <span>Iteration</span>
                     <span>{status.iteration || 0}</span>
                  </div>
                  <div className="info-row">
                     <span>Status</span>
                     <span className={status.running ? 'text-success' : 'text-muted'}>
                       {status.running ? (status.working_hours?.in_working_hours === false ? 'Sleeping' : 'Running') : 'Inactive'}
                     </span>
                  </div>
                  {status.working_hours && (
                    <div className="working-hours-detail">
                        <div className="info-row">
                            <span>Working Hours</span>
                            <span style={{ fontSize: '0.75rem' }}>{status.working_hours.config}</span>
                        </div>
                        {!status.working_hours.in_working_hours && (
                            <div className="info-row">
                                <span>Resumes In</span>
                                <span className="text-warning">{status.working_hours.sleep_duration}</span>
                            </div>
                        )}
                    </div>
                  )}
               </div>
            </div>
          )}

          <div className="section">
            <div className="section-header">
              <Download size={18} />
              <h3>Export</h3>
            </div>
            <div className="export-actions card">
              <button
                className="btn btn-secondary btn-block"
                onClick={async () => {
                  try {
                    await api.downloadSarif(sessionId);
                  } catch (err) {
                    console.error("Failed to download SARIF", err);
                    alert("Failed to download SARIF report. No findings may be available.");
                  }
                }}
                title="Download vulnerability findings in SARIF format"
              >
                <Download size={14} />
                <span>Download SARIF Report</span>
              </button>
              <p className="export-hint">
                SARIF format is compatible with GitHub Security, VS Code, and other security tools.
              </p>
            </div>
          </div>
        </div>
      </div>
      )}

      <style jsx>{`
        .session-detail { display: flex; flex-direction: column; gap: 2rem; }
        .detail-grid { display: grid; grid-template-columns: 1fr 340px; gap: 2rem; }
        .main-column { display: flex; flex-direction: column; gap: 2rem; min-width: 0; }
        .side-column { display: flex; flex-direction: column; gap: 2rem; min-width: 0; }
        .section-header { display: flex; align-items: center; gap: 10px; margin-bottom: 1rem; }
        .section-header h3 { font-size: 1rem; font-weight: 600; }
        .instance-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 1rem; }
        .todo-container { padding: 1rem; border-radius: var(--radius-md); max-height: 600px; overflow-y: auto; }
        .empty-state { padding: 2rem; text-align: center; color: var(--text-muted); font-size: 0.9rem; border: 1px dashed var(--border-color); border-radius: var(--radius-md); }
        .info-row { display: flex; justify-content: space-between; margin-bottom: 8px; font-size: 0.9rem; gap: 1rem; }
        .info-row span:last-child { text-align: right; word-break: break-word; }
        .text-success { color: var(--success); }
        .text-warning { color: var(--warning); }
        .export-actions { padding: 1rem; }
        .export-actions .btn { display: flex; align-items: center; justify-content: center; gap: 8px; width: 100%; padding: 0.75rem 1rem; }
        .btn-secondary { background: rgba(255, 255, 255, 0.1); color: var(--text-primary); border: 1px solid var(--border-color); border-radius: var(--radius-sm); cursor: pointer; transition: all 0.2s ease; }
        .btn-secondary:hover { background: rgba(255, 255, 255, 0.15); border-color: var(--accent-primary); }
        .btn-block { display: block; width: 100%; }
        .export-hint { font-size: 0.75rem; color: var(--text-muted); margin-top: 0.75rem; text-align: center; }
        .findings-section .section-header { flex-wrap: wrap; }
        .findings-view-toggle { display: flex; gap: 4px; margin-left: auto; }
        .findings-view-toggle .toggle-btn {
          display: flex;
          align-items: center;
          gap: 4px;
          padding: 4px 8px;
          font-size: 0.7rem;
          border-radius: var(--radius-sm);
          color: var(--text-muted);
          background: transparent;
          border: 1px solid transparent;
          cursor: pointer;
          transition: all 0.2s;
        }
        .findings-view-toggle .toggle-btn:hover {
          color: var(--text-secondary);
          background: rgba(255, 255, 255, 0.05);
        }
        .findings-view-toggle .toggle-btn.active {
          color: var(--accent-primary);
          background: rgba(59, 130, 246, 0.1);
          border-color: var(--accent-primary);
        }
        .findings-section > :global(.aggregated-findings-panel) .section-header,
        .findings-section > :global(.findings-panel) .section-header { display: none; }

        @media (max-width: 1024px) {
          .detail-grid { grid-template-columns: 1fr; }
          .side-column { order: -1; }
        }

        @media (max-width: 768px) {
          .instance-grid { grid-template-columns: 1fr; }
        }
      `}</style>
    </div>
  );
};

export default SessionDetail;
