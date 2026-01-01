import React, { useState, useMemo } from 'react';
import { Play, Clock, Activity, Search, Filter, X } from 'lucide-react';

const STATUS_OPTIONS = [
  { value: 'all', label: 'All Status' },
  { value: 'active', label: 'Running' },
  { value: 'paused', label: 'Paused' },
  { value: 'completed', label: 'Completed' },
  { value: 'failed', label: 'Failed' },
];

const Dashboard = ({ sessions, onSelectSession }) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  const activeSessions = sessions.filter(s => s.status === 'active');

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
            <div key={session.id} className="session-card card" onClick={() => onSelectSession(session.id)}>
              <div className="session-card-header">
                <span className={`status-badge ${session.status}`}>
                  {session.status === 'active' ? 'Running' : 'Finished'}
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
                </div>
                <button className="btn-icon">
                  <Play size={16} />
                </button>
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

        .session-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
          gap: 1.5rem;
        }

        .session-card {
          cursor: pointer;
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
        }

        .btn-icon {
          color: var(--accent-primary);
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
