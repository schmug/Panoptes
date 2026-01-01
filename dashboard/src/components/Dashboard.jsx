import React from 'react';
import { Play, Clock, Activity, AlertCircle } from 'lucide-react';

const Dashboard = ({ sessions, onSelectSession }) => {
  const activeSessions = sessions.filter(s => s.status === 'active');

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
        <h3>Recent Activity</h3>
        <div className="session-grid">
          {sessions.map(session => (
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

      <style jsx>{`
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

        .session-list-section h3 {
          margin-bottom: 1.5rem;
          font-size: 1.1rem;
          color: var(--text-primary);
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
