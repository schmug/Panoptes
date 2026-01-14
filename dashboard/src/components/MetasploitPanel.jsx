import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Shield, Target, Terminal, RefreshCw, Play, StopCircle, Info, Activity, Search, ChevronLeft, ChevronRight } from 'lucide-react';
import * as api from '../api';

const MetasploitPanel = ({ sessionId }) => {
  const [activeTab, setActiveTab] = useState('overview');
  const [metasploitData, setMetasploitData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const isMountedRef = useRef(true);

  // Fetch Metasploit data
  const fetchMetasploitData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getMetasploitStatus(sessionId);
      if (isMountedRef.current) {
        setMetasploitData(data);
      }
    } catch (err) {
      if (isMountedRef.current) {
        setError('Failed to fetch Metasploit data');
      }
    } finally {
      if (isMountedRef.current) {
        setLoading(false);
      }
    }
  }, [sessionId]);

  // Set up polling
  useEffect(() => {
    isMountedRef.current = true;
    const timer = setTimeout(() => {
      void fetchMetasploitData();
    }, 0);

    const interval = setInterval(() => {
      void fetchMetasploitData();
    }, 10000); // Poll every 10 seconds

    return () => {
      isMountedRef.current = false;
      clearTimeout(timer);
      clearInterval(interval);
    };
  }, [fetchMetasploitData]);

  return (
    <div className="metasploit-panel">
      <div className="panel-header">
        <div className="header-left">
          <Shield size={18} />
          <h3>Metasploit Integration</h3>
          <button
            className="btn-icon"
            onClick={() => void fetchMetasploitData()}
            disabled={loading}
            title="Refresh"
          >
            <RefreshCw size={14} className={loading ? 'spinning' : ''} />
          </button>
        </div>
      </div>

      <div className="tabs">
        <button
          className={`tab ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          <Info size={14} />
          Overview
        </button>
        <button
          className={`tab ${activeTab === 'exploits' ? 'active' : ''}`}
          onClick={() => setActiveTab('exploits')}
        >
          <Target size={14} />
          Exploits
        </button>
        <button
          className={`tab ${activeTab === 'sessions' ? 'active' : ''}`}
          onClick={() => setActiveTab('sessions')}
        >
          <Terminal size={14} />
          Sessions
        </button>
      </div>

      <div className="panel-content">
        {error && (
          <div className="error-message">
            <span>{error}</span>
          </div>
        )}

        {activeTab === 'overview' && (
          <OverviewTab metasploitData={metasploitData} loading={loading} />
        )}
        {activeTab === 'exploits' && (
          <ExploitsTab metasploitData={metasploitData} loading={loading} sessionId={sessionId} />
        )}
        {activeTab === 'sessions' && (
          <SessionsTab metasploitData={metasploitData} loading={loading} />
        )}
      </div>

      <style jsx>{`
        .metasploit-panel {
          background: var(--bg-secondary);
          border: 1px solid var(--border-color);
          border-radius: 8px;
          overflow: hidden;
        }
        .panel-header {
          padding: 12px 16px;
          border-bottom: 1px solid var(--border-color);
          background: var(--bg-tertiary);
        }
        .header-left {
          display: flex;
          align-items: center;
          gap: 10px;
        }
        .header-left h3 {
          margin: 0;
          font-size: 1rem;
          font-weight: 600;
          color: var(--text-primary);
        }
        .tabs {
          display: flex;
          gap: 4px;
          padding: 8px 16px;
          background: var(--bg-tertiary);
          border-bottom: 1px solid var(--border-color);
        }
        .tab {
          display: flex;
          align-items: center;
          gap: 6px;
          padding: 6px 12px;
          background: transparent;
          border: 1px solid transparent;
          border-radius: 4px;
          color: var(--text-secondary);
          font-size: 0.85rem;
          cursor: pointer;
          transition: all 0.2s;
        }
        .tab:hover {
          background: rgba(255, 255, 255, 0.05);
          color: var(--text-primary);
        }
        .tab.active {
          background: var(--accent-primary);
          color: white;
          border-color: var(--accent-primary);
        }
        .panel-content {
          padding: 16px;
          min-height: 200px;
        }
        .error-message {
          padding: 12px;
          background: rgba(239, 68, 68, 0.1);
          border: 1px solid var(--error);
          border-radius: 4px;
          color: var(--error);
          font-size: 0.85rem;
        }
        .btn-icon {
          background: none;
          border: none;
          color: var(--text-secondary);
          cursor: pointer;
          padding: 4px;
          border-radius: 4px;
          transition: all 0.2s;
        }
        .btn-icon:hover {
          background: rgba(255, 255, 255, 0.1);
          color: var(--text-primary);
        }
        .btn-icon:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }
        .spinning {
          animation: spin 1s linear infinite;
        }
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
};

const OverviewTab = ({ metasploitData, loading }) => {
  if (loading && !metasploitData) {
    return <div className="loading">Loading Metasploit status...</div>;
  }

  if (!metasploitData) {
    return <div className="no-data">No Metasploit data available</div>;
  }

  const status = metasploitData.status || {};
  const stats = metasploitData.stats || {};

  return (
    <div className="overview-tab">
      <div className="status-card card">
        <div className="card-header">
          <Activity size={16} />
          <h4>Connection Status</h4>
        </div>
        <div className="status-row">
          <span className="label">Status:</span>
          <span className={`status-badge ${status.connected ? 'connected' : 'disconnected'}`}>
            {status.connected ? 'Connected' : 'Disconnected'}
          </span>
        </div>
        {status.version && (
          <div className="status-row">
            <span className="label">Version:</span>
            <span className="value">{status.version}</span>
          </div>
        )}
        {status.host && (
          <div className="status-row">
            <span className="label">Host:</span>
            <span className="value">{status.host}</span>
          </div>
        )}
      </div>

      <div className="stats-grid">
        <div className="stat-card card">
          <div className="stat-value">{stats.total_exploits || 0}</div>
          <div className="stat-label">Available Exploits</div>
        </div>
        <div className="stat-card card">
          <div className="stat-value">{stats.active_sessions || 0}</div>
          <div className="stat-label">Active Sessions</div>
        </div>
        <div className="stat-card card">
          <div className="stat-value">{stats.completed_exploits || 0}</div>
          <div className="stat-label">Completed Exploits</div>
        </div>
      </div>

      <style jsx>{`
        .overview-tab { display: flex; flex-direction: column; gap: 16px; }
        .loading, .no-data {
          text-align: center;
          color: var(--text-muted);
          padding: 40px 20px;
          font-size: 0.9rem;
        }
        .card {
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: 6px;
          padding: 16px;
        }
        .card-header {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-bottom: 12px;
          color: var(--text-primary);
        }
        .card-header h4 {
          margin: 0;
          font-size: 0.9rem;
          font-weight: 600;
        }
        .status-row {
          display: flex;
          align-items: center;
          gap: 8px;
          padding: 6px 0;
          font-size: 0.85rem;
        }
        .label {
          color: var(--text-secondary);
          min-width: 80px;
        }
        .value {
          color: var(--text-primary);
          font-family: monospace;
        }
        .status-badge {
          padding: 2px 8px;
          border-radius: 12px;
          font-size: 0.75rem;
          font-weight: 600;
          text-transform: uppercase;
        }
        .status-badge.connected {
          background: rgba(34, 197, 94, 0.2);
          color: var(--success);
        }
        .status-badge.disconnected {
          background: rgba(239, 68, 68, 0.2);
          color: var(--error);
        }
        .stats-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
          gap: 12px;
        }
        .stat-card {
          text-align: center;
          padding: 20px 16px;
        }
        .stat-value {
          font-size: 2rem;
          font-weight: 700;
          color: var(--accent-primary);
          margin-bottom: 4px;
        }
        .stat-label {
          font-size: 0.75rem;
          color: var(--text-muted);
          text-transform: uppercase;
          letter-spacing: 0.5px;
        }
      `}</style>
    </div>
  );
};

const ExploitsTab = ({ metasploitData, loading, sessionId }) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [rankFilter, setRankFilter] = useState('all');
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 10;

  if (loading && !metasploitData) {
    return <div className="loading">Loading exploits...</div>;
  }

  const exploits = metasploitData?.exploits || [];

  if (exploits.length === 0) {
    return <div className="no-data">No exploits available</div>;
  }

  // Filter exploits based on search and rank
  const filteredExploits = exploits.filter(exploit => {
    const matchesSearch = !searchTerm ||
      (exploit.name && exploit.name.toLowerCase().includes(searchTerm.toLowerCase())) ||
      (exploit.description && exploit.description.toLowerCase().includes(searchTerm.toLowerCase()));

    const matchesRank = rankFilter === 'all' ||
      (exploit.rank && exploit.rank.toLowerCase() === rankFilter.toLowerCase());

    return matchesSearch && matchesRank;
  });

  // Pagination
  const totalPages = Math.ceil(filteredExploits.length / itemsPerPage);
  const startIndex = (currentPage - 1) * itemsPerPage;
  const endIndex = startIndex + itemsPerPage;
  const paginatedExploits = filteredExploits.slice(startIndex, endIndex);

  // Reset to page 1 when filters change
  useEffect(() => {
    setCurrentPage(1);
  }, [searchTerm, rankFilter]);

  // Get unique ranks for filter dropdown
  const uniqueRanks = [...new Set(exploits.map(e => e.rank).filter(Boolean))];

  const handleRunExploit = async (exploit) => {
    try {
      await api.runMetasploitExploit(sessionId, exploit.id);
    } catch (err) {
      // Error handling
    }
  };

  return (
    <div className="exploits-tab">
      <div className="exploits-controls">
        <div className="search-box">
          <Search size={16} />
          <input
            type="text"
            placeholder="Search exploits..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>
        <div className="filter-box">
          <label>Rank:</label>
          <select value={rankFilter} onChange={(e) => setRankFilter(e.target.value)}>
            <option value="all">All Ranks</option>
            {uniqueRanks.map((rank, idx) => (
              <option key={idx} value={rank}>{rank}</option>
            ))}
          </select>
        </div>
        <div className="results-count">
          {filteredExploits.length} of {exploits.length} exploits
        </div>
      </div>

      <div className="exploits-list">
        {paginatedExploits.map((exploit, index) => (
          <div key={index} className="exploit-card card">
            <div className="exploit-header">
              <Target size={16} />
              <span className="exploit-name">{exploit.name || 'Unknown Exploit'}</span>
            </div>
            {exploit.description && (
              <div className="exploit-description">{exploit.description}</div>
            )}
            <div className="exploit-footer">
              <div className="exploit-meta">
                {exploit.rank && <span className="rank">{exploit.rank}</span>}
                {exploit.target && <span className="target">{exploit.target}</span>}
              </div>
              <button
                className="btn-primary"
                onClick={() => handleRunExploit(exploit)}
                title="Run Exploit"
              >
                <Play size={14} />
                Run
              </button>
            </div>
          </div>
        ))}
      </div>

      {totalPages > 1 && (
        <div className="pagination">
          <button
            className="page-btn"
            onClick={() => setCurrentPage(prev => Math.max(1, prev - 1))}
            disabled={currentPage === 1}
          >
            <ChevronLeft size={16} />
            Previous
          </button>
          <span className="page-info">
            Page {currentPage} of {totalPages}
          </span>
          <button
            className="page-btn"
            onClick={() => setCurrentPage(prev => Math.min(totalPages, prev + 1))}
            disabled={currentPage === totalPages}
          >
            Next
            <ChevronRight size={16} />
          </button>
        </div>
      )}

      <style jsx>{`
        .exploits-tab { display: flex; flex-direction: column; gap: 12px; }
        .loading, .no-data {
          text-align: center;
          color: var(--text-muted);
          padding: 40px 20px;
          font-size: 0.9rem;
        }
        .exploits-controls {
          display: flex;
          gap: 12px;
          align-items: center;
          padding: 12px;
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: 6px;
          flex-wrap: wrap;
        }
        .search-box {
          display: flex;
          align-items: center;
          gap: 8px;
          flex: 1;
          min-width: 200px;
          background: var(--bg-secondary);
          border: 1px solid var(--border-color);
          border-radius: 4px;
          padding: 6px 10px;
        }
        .search-box input {
          flex: 1;
          background: transparent;
          border: none;
          outline: none;
          color: var(--text-primary);
          font-size: 0.85rem;
        }
        .filter-box {
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 0.85rem;
        }
        .filter-box label {
          color: var(--text-secondary);
          font-weight: 500;
        }
        .filter-box select {
          background: var(--bg-secondary);
          border: 1px solid var(--border-color);
          border-radius: 4px;
          padding: 6px 10px;
          color: var(--text-primary);
          font-size: 0.85rem;
          cursor: pointer;
        }
        .results-count {
          margin-left: auto;
          font-size: 0.75rem;
          color: var(--text-muted);
        }
        .exploits-list {
          display: flex;
          flex-direction: column;
          gap: 12px;
        }
        .card {
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: 6px;
          padding: 12px;
          transition: all 0.2s;
        }
        .card:hover {
          border-color: var(--accent-primary);
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
        }
        .exploit-header {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-bottom: 8px;
          color: var(--text-primary);
        }
        .exploit-name {
          font-size: 0.9rem;
          font-weight: 600;
          font-family: monospace;
        }
        .exploit-description {
          font-size: 0.85rem;
          color: var(--text-secondary);
          margin-bottom: 12px;
          line-height: 1.4;
        }
        .exploit-footer {
          display: flex;
          justify-content: space-between;
          align-items: center;
        }
        .exploit-meta {
          display: flex;
          gap: 8px;
          font-size: 0.75rem;
        }
        .rank, .target {
          padding: 2px 6px;
          border-radius: 4px;
          background: rgba(255, 255, 255, 0.05);
          color: var(--text-muted);
        }
        .btn-primary {
          display: flex;
          align-items: center;
          gap: 4px;
          padding: 6px 12px;
          background: var(--accent-primary);
          color: white;
          border: none;
          border-radius: 4px;
          font-size: 0.8rem;
          cursor: pointer;
          transition: all 0.2s;
        }
        .btn-primary:hover {
          background: var(--accent-secondary);
          transform: translateY(-1px);
        }
        .pagination {
          display: flex;
          align-items: center;
          justify-content: center;
          gap: 16px;
          padding: 12px;
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: 6px;
        }
        .page-btn {
          display: flex;
          align-items: center;
          gap: 4px;
          padding: 6px 12px;
          background: var(--accent-primary);
          color: white;
          border: none;
          border-radius: 4px;
          font-size: 0.8rem;
          cursor: pointer;
          transition: all 0.2s;
        }
        .page-btn:hover:not(:disabled) {
          background: var(--accent-secondary);
        }
        .page-btn:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }
        .page-info {
          font-size: 0.85rem;
          color: var(--text-secondary);
          font-weight: 500;
        }
      `}</style>
    </div>
  );
};

const SessionsTab = ({ metasploitData, loading }) => {
  const [selectedSession, setSelectedSession] = useState(null);
  const [commandInput, setCommandInput] = useState('');
  const [commandHistory, setCommandHistory] = useState([]);
  const [executing, setExecuting] = useState(false);
  const scrollRef = useRef(null);
  const isMountedRef = useRef(true);

  // Set up component lifecycle
  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  // Auto-scroll to bottom when new command history arrives
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [commandHistory]);

  if (loading && !metasploitData) {
    return <div className="loading">Loading sessions...</div>;
  }

  const sessions = metasploitData?.sessions || [];

  if (sessions.length === 0) {
    return <div className="no-data">No active sessions</div>;
  }

  const handleSessionSelect = (session) => {
    setSelectedSession(session);
    setCommandHistory([]);
  };

  const handleExecuteCommand = async (e) => {
    e.preventDefault();
    if (!commandInput.trim() || !selectedSession || executing) {
      return;
    }

    const command = commandInput.trim();
    setExecuting(true);

    // Add command to history
    setCommandHistory(prev => [...prev, { type: 'command', text: command }]);
    setCommandInput('');

    try {
      const result = await api.executeSessionCommand(selectedSession.id, command);
      if (isMountedRef.current) {
        setCommandHistory(prev => [...prev, { type: 'output', text: result.output || 'Command executed' }]);
      }
    } catch (err) {
      if (isMountedRef.current) {
        setCommandHistory(prev => [...prev, { type: 'error', text: err.message || 'Command failed' }]);
      }
    } finally {
      if (isMountedRef.current) {
        setExecuting(false);
      }
    }
  };

  return (
    <div className="sessions-tab">
      <div className="sessions-container">
        <div className="sessions-list">
          {sessions.map((session, index) => (
            <div
              key={index}
              className={`session-card card ${selectedSession?.id === session.id ? 'selected' : ''}`}
              onClick={() => handleSessionSelect(session)}
            >
              <div className="session-header">
                <Terminal size={16} />
                <span className="session-id">Session #{session.id || index + 1}</span>
                <div className="flex-spacer" />
                <span className={`status-dot ${session.status || 'active'}`} />
              </div>
              <div className="session-details">
                {session.target && (
                  <div className="detail-row">
                    <span className="detail-label">Target:</span>
                    <span className="detail-value">{session.target}</span>
                  </div>
                )}
                {session.type && (
                  <div className="detail-row">
                    <span className="detail-label">Type:</span>
                    <span className="detail-value">{session.type}</span>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>

        {selectedSession && (
          <div className="shell-container">
            <div className="shell-header">
              <Terminal size={16} />
              <span>Shell - Session #{selectedSession.id}</span>
            </div>
            <div className="shell-output" ref={scrollRef}>
              {commandHistory.length === 0 && (
                <div className="shell-welcome">
                  Enter commands to execute in Session #{selectedSession.id}
                </div>
              )}
              {commandHistory.map((entry, index) => (
                <div key={index} className={`shell-line ${entry.type}`}>
                  {entry.type === 'command' && <span className="prompt">$ </span>}
                  <span className="text">{entry.text}</span>
                </div>
              ))}
            </div>
            <form className="shell-input-form" onSubmit={handleExecuteCommand}>
              <span className="input-prompt">$</span>
              <input
                type="text"
                className="shell-input"
                value={commandInput}
                onChange={(e) => setCommandInput(e.target.value)}
                placeholder="Enter command..."
                disabled={executing}
              />
              <button type="submit" className="btn-execute" disabled={executing || !commandInput.trim()}>
                <Play size={14} />
                Execute
              </button>
            </form>
          </div>
        )}
      </div>

      <style jsx>{`
        .sessions-tab { display: flex; flex-direction: column; gap: 12px; height: 100%; }
        .loading, .no-data {
          text-align: center;
          color: var(--text-muted);
          padding: 40px 20px;
          font-size: 0.9rem;
        }
        .sessions-container {
          display: grid;
          grid-template-columns: 300px 1fr;
          gap: 12px;
          height: 500px;
        }
        .sessions-list {
          display: flex;
          flex-direction: column;
          gap: 8px;
          overflow-y: auto;
          padding-right: 4px;
        }
        .card {
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: 6px;
          padding: 12px;
          cursor: pointer;
          transition: all 0.2s;
        }
        .card:hover {
          border-color: var(--accent-primary);
        }
        .card.selected {
          background: rgba(59, 130, 246, 0.1);
          border-color: var(--accent-primary);
        }
        .session-header {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-bottom: 8px;
          color: var(--text-primary);
        }
        .flex-spacer { flex: 1; }
        .session-id {
          font-size: 0.85rem;
          font-weight: 600;
          font-family: monospace;
        }
        .status-dot {
          width: 8px;
          height: 8px;
          border-radius: 50%;
        }
        .status-dot.active {
          background: var(--success);
          box-shadow: 0 0 8px var(--success);
        }
        .status-dot.closed {
          background: var(--text-muted);
        }
        .session-details {
          display: flex;
          flex-direction: column;
          gap: 4px;
        }
        .detail-row {
          display: flex;
          gap: 8px;
          font-size: 0.75rem;
        }
        .detail-label {
          color: var(--text-secondary);
          min-width: 50px;
        }
        .detail-value {
          color: var(--text-primary);
          font-family: monospace;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
        .shell-container {
          display: flex;
          flex-direction: column;
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: 6px;
          overflow: hidden;
        }
        .shell-header {
          display: flex;
          align-items: center;
          gap: 8px;
          padding: 10px 12px;
          background: var(--bg-secondary);
          border-bottom: 1px solid var(--border-color);
          color: var(--text-primary);
          font-size: 0.85rem;
          font-weight: 600;
        }
        .shell-output {
          flex: 1;
          overflow-y: auto;
          padding: 12px;
          font-family: 'Courier New', monospace;
          font-size: 0.85rem;
          line-height: 1.5;
          background: #1a1a1a;
        }
        .shell-welcome {
          color: var(--text-muted);
          font-style: italic;
        }
        .shell-line {
          margin-bottom: 4px;
        }
        .shell-line.command {
          color: #4ade80;
        }
        .shell-line.output {
          color: var(--text-primary);
          white-space: pre-wrap;
          margin-left: 12px;
        }
        .shell-line.error {
          color: var(--error);
          margin-left: 12px;
        }
        .shell-line .prompt {
          color: #3b82f6;
          margin-right: 4px;
        }
        .shell-input-form {
          display: flex;
          align-items: center;
          gap: 8px;
          padding: 10px 12px;
          background: var(--bg-secondary);
          border-top: 1px solid var(--border-color);
        }
        .input-prompt {
          color: #3b82f6;
          font-family: 'Courier New', monospace;
          font-weight: bold;
        }
        .shell-input {
          flex: 1;
          background: transparent;
          border: none;
          outline: none;
          color: var(--text-primary);
          font-family: 'Courier New', monospace;
          font-size: 0.85rem;
        }
        .btn-execute {
          display: flex;
          align-items: center;
          gap: 4px;
          padding: 6px 12px;
          background: var(--accent-primary);
          color: white;
          border: none;
          border-radius: 4px;
          font-size: 0.8rem;
          cursor: pointer;
          transition: all 0.2s;
        }
        .btn-execute:hover:not(:disabled) {
          background: var(--accent-secondary);
        }
        .btn-execute:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }
      `}</style>
    </div>
  );
};

export default MetasploitPanel;
