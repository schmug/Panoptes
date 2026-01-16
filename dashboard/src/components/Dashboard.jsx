import React, { useState, useMemo } from 'react';
import { Play, Pause, Square, Clock, Activity, AlertTriangle, Search, Filter, X, DollarSign } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import * as api from '../api';

const STATUS_OPTIONS = [
  { value: 'all', label: 'All Status' },
  { value: 'active', label: 'Running' },
  { value: 'paused', label: 'Paused' },
  { value: 'completed', label: 'Completed' },
  { value: 'failed', label: 'Failed' },
];

// Inline stop confirmation dialog for session cards
const InlineStopDialog = ({ isOpen, onClose, onConfirm, sessionId }) => {
  if (!isOpen) return null;

  return (
    <div className="inline-dialog-overlay" onClick={onClose}>
      <motion.div
        className="inline-dialog-content"
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.95 }}
        onClick={e => e.stopPropagation()}
      >
        <div className="inline-dialog-header">
          <AlertTriangle size={18} className="text-warning" />
          <span>Stop session {sessionId}?</span>
        </div>
        <div className="inline-dialog-actions">
          <button className="btn-sm btn-secondary" onClick={onClose}>Cancel</button>
          <button className="btn-sm btn-danger" onClick={onConfirm}>Stop</button>
        </div>
      </motion.div>
      <style jsx>{`
        .inline-dialog-overlay {
          position: fixed;
          inset: 0;
          background: rgba(0, 0, 0, 0.5);
          display: flex;
          align-items: center;
          justify-content: center;
          z-index: 50;
        }
        .inline-dialog-content {
          background: var(--bg-secondary);
          border-radius: var(--radius-md);
          padding: 1rem;
          border: 1px solid var(--border-color);
          min-width: 250px;
        }
        .inline-dialog-header {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-bottom: 1rem;
          font-size: 0.9rem;
        }
        .text-warning { color: var(--warning); }
        .inline-dialog-actions {
          display: flex;
          justify-content: flex-end;
          gap: 8px;
        }
        .btn-sm {
          padding: 0.25rem 0.75rem;
          font-size: 0.8rem;
          border-radius: var(--radius-sm);
          cursor: pointer;
        }
        .btn-sm:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }
        .btn-secondary {
          background: var(--bg-tertiary);
          color: var(--text-primary);
          border: 1px solid var(--border-color);
        }
        .btn-danger {
          background: var(--error);
          color: white;
          border: none;
        }
      `}</style>
    </div>
  );
};

const Dashboard = ({ sessions, onSelectSession }) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  const activeSessions = sessions.filter(s => s.status === 'active');
  const [pausedSessions, setPausedSessions] = useState({});
  const [stopDialogSession, setStopDialogSession] = useState(null);

  const handlePause = async (e, sessionId) => {
    e.stopPropagation();
    await api.pauseSession(sessionId);
    setPausedSessions(prev => ({ ...prev, [sessionId]: true }));
  };

  const handleResume = async (e, sessionId) => {
    e.stopPropagation();
    await api.resumeSession(sessionId);
    setPausedSessions(prev => ({ ...prev, [sessionId]: false }));
  };

  const handleStopClick = (e, sessionId) => {
    e.stopPropagation();
    setStopDialogSession(sessionId);
  };

  const handleStopConfirm = async () => {
    if (stopDialogSession) {
      await api.stopSession(stopDialogSession);
      setStopDialogSession(null);
    }
  };

  // Filter sessions based on search query and status filter
  const filteredSessions = useMemo(() => {
    return sessions.filter(session => {
      // Status filter
      if (statusFilter !== 'all' && session.status !== statusFilter) {
        return false;
      }

      // Search filter (case-insensitive)
      if (searchQuery.trim()) {
        const query = searchQuery.toLowerCase();
        const searchableFields = [
          session.id,
          session.config,
          session.instructions,
          session.model,
        ].filter(Boolean);

        return searchableFields.some(field =>
          field.toLowerCase().includes(query)
        );
      }

      return true;
    });
  }, [sessions, searchQuery, statusFilter]);

  const clearFilters = () => {
    setSearchQuery('');
    setStatusFilter('all');
  };

  const hasActiveFilters = searchQuery.trim() || statusFilter !== 'all';

  return (
    <div className="dashboard-view">
      <AnimatePresence>
        {stopDialogSession && (
          <InlineStopDialog
            isOpen={!!stopDialogSession}
            sessionId={stopDialogSession}
            onClose={() => setStopDialogSession(null)}
            onConfirm={handleStopConfirm}
          />
        )}
      </AnimatePresence>

      <div className="stats-grid">
        <div className="stat-card card">
          <div className="stat-icon active"><Activity size={24} /></div>
          <div className="stat-info">
            <span className="stat-label">Active Sessions</span>
            <span className="stat-value">{activeSessions.length}</span>
          </div>
        </div>
        <div className="stat-card card">
          <div className="stat-icon"><Clock size={24} /></div>
          <div className="stat-info">
            <span className="stat-label">Total Sessions</span>
            <span className="stat-value">{sessions.length}</span>
          </div>
        </div>
      </div>

      <div className="session-list-section">
        <div className="session-list-header">
          <h3>Recent Activity</h3>
          <span className="result-count">
            {filteredSessions.length} of {sessions.length} session{sessions.length !== 1 ? 's' : ''}
          </span>
        </div>

        <div className="filter-bar">
          <div className="search-input-wrapper">
            <Search size={16} className="search-icon" />
            <input
              type="text"
              className="search-input"
              placeholder="Search sessions..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            {searchQuery && (
              <button
                className="clear-search-btn"
                onClick={() => setSearchQuery('')}
                aria-label="Clear search"
              >
                <X size={14} />
              </button>
            )}
          </div>

          <div className="filter-dropdown-wrapper">
            <Filter size={16} className="filter-icon" />
            <select
              className="filter-dropdown"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              {STATUS_OPTIONS.map(option => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>

          {hasActiveFilters && (
            <button className="clear-filters-btn" onClick={clearFilters}>
              <X size={14} />
              Clear filters
            </button>
          )}
        </div>

        <div className="session-grid">
          {filteredSessions.length === 0 ? (
            <div className="no-results">
              <p>No sessions match your filters</p>
              {hasActiveFilters && (
                <button className="btn-link" onClick={clearFilters}>
                  Clear filters
                </button>
              )}
            </div>
          ) : filteredSessions.map(session => (
            <div
              key={session.id}
              className="session-card card"
              onClick={() => onSelectSession(session.id)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  onSelectSession(session.id);
                }
              }}
              tabIndex={0}
              role="button"
              aria-label={`View session ${session.id}`}
            >
              <div className="session-card-header">
                <span className={`status-badge ${session.status}`}>
                  {session.status === 'active' ? (pausedSessions[session.id] ? 'Paused' : 'Running') : 'Finished'}
                </span>
                <span className="session-date">{(() => {
                  const parts = session.id.split('_');
                  const timestamp = parts.length > 1 ? parseInt(parts[1], 10) : null;
                  const date = timestamp && !isNaN(timestamp) ? new Date(timestamp * 1000) : null;
                  return date ? date.toLocaleString() : 'Unknown';
                })()}</span>
              </div>
              <h4>{session.id}</h4>
              <div className="session-card-footer">
                <div className="session-meta">
                   {session.model && <span>{session.model}</span>}
                   {session.total_cost > 0 && (
                     <span className="session-cost">
                       <DollarSign size={12} />
                       {session.total_cost_formatted || `$${session.total_cost.toFixed(4)}`}
                     </span>
                   )}
                </div>
                {session.status === 'active' ? (
                  <div className="session-controls">
                    {pausedSessions[session.id] ? (
                      <button
                        className="btn-control-sm btn-play"
                        onClick={(e) => handleResume(e, session.id)}
                        title="Resume"
                        aria-label="Resume session"
                      >
                        <Play size={14} />
                      </button>
                    ) : (
                      <button
                        className="btn-control-sm btn-pause"
                        onClick={(e) => handlePause(e, session.id)}
                        title="Pause"
                        aria-label="Pause session"
                      >
                        <Pause size={14} />
                      </button>
                    )}
                    <button
                      className="btn-control-sm btn-stop"
                      onClick={(e) => handleStopClick(e, session.id)}
                      title="Stop"
                      aria-label="Stop session"
                    >
                      <Square size={14} />
                    </button>
                  </div>
                ) : (
                  <button className="btn-icon" aria-label="View session">
                    <Play size={16} />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      <style jsx="true">{`
        .dashboard-view {
          display: flex;
          flex-direction: column;
          gap: 2rem;
        }

        .stats-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
          gap: 1.5rem;
        }

        .stat-card {
          display: flex;
          align-items: center;
          gap: 1.5rem;
        }

        .stat-icon {
          width: 48px;
          height: 48px;
          border-radius: 12px;
          background: var(--bg-tertiary);
          display: flex;
          align-items: center;
          justify-content: center;
          color: var(--text-secondary);
        }

        .stat-icon.active {
          background: rgba(16, 185, 129, 0.1);
          color: var(--success);
        }

        .stat-label {
          display: block;
          font-size: 0.8rem;
          color: var(--text-muted);
          font-weight: 600;
        }

        .stat-value {
          display: block;
          font-size: 1.5rem;
          font-weight: 700;
        }

        .session-list-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 1rem;
        }

        .session-list-header h3 {
          font-size: 1.1rem;
          color: var(--text-primary);
          margin: 0;
        }

        .result-count {
          font-size: 0.85rem;
          color: var(--text-muted);
        }

        .filter-bar {
          display: flex;
          gap: 1rem;
          margin-bottom: 1.5rem;
          flex-wrap: wrap;
          align-items: center;
        }

        .search-input-wrapper {
          position: relative;
          flex: 1;
          min-width: 200px;
          max-width: 400px;
        }

        .search-icon {
          position: absolute;
          left: 12px;
          top: 50%;
          transform: translateY(-50%);
          color: var(--text-muted);
          pointer-events: none;
        }

        .search-input {
          width: 100%;
          padding: 0.6rem 2.5rem 0.6rem 2.5rem;
          border: 1px solid var(--border-color);
          border-radius: var(--radius-sm);
          background: var(--bg-secondary);
          color: var(--text-primary);
          font-size: 0.9rem;
          transition: border-color 0.2s, box-shadow 0.2s;
        }

        .search-input:focus {
          outline: none;
          border-color: var(--accent-primary);
          box-shadow: 0 0 0 3px var(--accent-glow);
        }

        .search-input::placeholder {
          color: var(--text-muted);
        }

        .clear-search-btn {
          position: absolute;
          right: 8px;
          top: 50%;
          transform: translateY(-50%);
          padding: 4px;
          border-radius: 4px;
          color: var(--text-muted);
          transition: color 0.2s, background 0.2s;
        }

        .clear-search-btn:hover {
          color: var(--text-primary);
          background: rgba(255, 255, 255, 0.1);
        }

        .clear-search-btn:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }

        .filter-dropdown-wrapper {
          position: relative;
          display: flex;
          align-items: center;
        }

        .filter-icon {
          position: absolute;
          left: 10px;
          color: var(--text-muted);
          pointer-events: none;
        }

        .filter-dropdown {
          padding: 0.6rem 2rem 0.6rem 2.25rem;
          border: 1px solid var(--border-color);
          border-radius: var(--radius-sm);
          background: var(--bg-secondary);
          color: var(--text-primary);
          font-size: 0.9rem;
          cursor: pointer;
          transition: border-color 0.2s;
          appearance: none;
          background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%236b7280' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
          background-repeat: no-repeat;
          background-position: right 10px center;
        }

        .filter-dropdown:focus {
          outline: none;
          border-color: var(--accent-primary);
        }

        .filter-dropdown:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }

        .filter-dropdown option {
          background: var(--bg-secondary);
          color: var(--text-primary);
        }

        .clear-filters-btn {
          display: flex;
          align-items: center;
          gap: 6px;
          padding: 0.5rem 0.75rem;
          border-radius: var(--radius-sm);
          font-size: 0.85rem;
          color: var(--text-secondary);
          transition: color 0.2s, background 0.2s;
        }

        .clear-filters-btn:hover {
          color: var(--text-primary);
          background: rgba(255, 255, 255, 0.05);
        }

        .clear-filters-btn:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }

        .no-results {
          grid-column: 1 / -1;
          text-align: center;
          padding: 3rem 1rem;
          color: var(--text-muted);
        }

        .no-results p {
          margin-bottom: 1rem;
        }

        .btn-link {
          color: var(--accent-primary);
          font-size: 0.9rem;
          transition: color 0.2s;
        }

        .btn-link:hover {
          color: var(--accent-secondary);
          text-decoration: underline;
        }

        .btn-link:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }

        .session-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
          gap: 1.5rem;
        }

        .session-card {
          cursor: pointer;
        }

        .session-card:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }

        .session-card-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 1rem;
        }

        .status-badge {
          padding: 2px 8px;
          border-radius: 4px;
          font-size: 0.7rem;
          font-weight: 700;
          text-transform: uppercase;
        }

        .status-badge.active {
          background: rgba(16, 185, 129, 0.1);
          color: var(--success);
        }

        .status-badge.finished {
          background: rgba(102, 102, 113, 0.1);
          color: var(--text-muted);
        }

        .session-date {
          font-size: 0.75rem;
          color: var(--text-muted);
        }

        .session-card h4 {
          font-size: 1rem;
          margin-bottom: 1rem;
        }

        .session-card-footer {
          display: flex;
          justify-content: space-between;
          align-items: center;
          border-top: 1px solid var(--border-color);
          padding-top: 1rem;
        }

        .session-meta {
          font-size: 0.8rem;
          color: var(--text-muted);
          display: flex;
          flex-direction: column;
          gap: 4px;
        }

        .session-cost {
          display: flex;
          align-items: center;
          gap: 2px;
          color: var(--success);
          font-weight: 500;
        }

        .btn-icon {
          color: var(--accent-primary);
        }

        .btn-icon:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }

        .session-controls {
          display: flex;
          align-items: center;
          gap: 6px;
        }

        .btn-control-sm {
          width: 28px;
          height: 28px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          border: 1.5px solid var(--border-color);
          background: var(--bg-tertiary);
          color: var(--text-secondary);
          transition: all 0.2s ease;
          cursor: pointer;
        }

        .btn-control-sm:hover {
          transform: scale(1.1);
        }

        .btn-control-sm:active {
          transform: scale(0.95);
        }

        .btn-control-sm:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }

        .btn-play {
          border-color: var(--success);
          color: var(--success);
        }

        .btn-play:hover {
          background: rgba(16, 185, 129, 0.15);
          box-shadow: 0 0 8px rgba(16, 185, 129, 0.3);
        }

        .btn-pause {
          border-color: var(--warning);
          color: var(--warning);
        }

        .btn-pause:hover {
          background: rgba(245, 158, 11, 0.15);
          box-shadow: 0 0 8px rgba(245, 158, 11, 0.3);
        }

        .btn-stop {
          border-color: var(--error);
          color: var(--error);
        }

        .btn-stop:hover {
          background: rgba(239, 68, 68, 0.15);
          box-shadow: 0 0 8px rgba(239, 68, 68, 0.3);
        }

        @media (max-width: 768px) {
          .stats-grid { grid-template-columns: 1fr; }
          .session-grid { grid-template-columns: 1fr; }
          .session-card h4 { font-size: 0.9rem; word-break: break-word; }
        }
      `}</style>
    </div>
  );
};

export default Dashboard;
