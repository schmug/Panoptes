import React, { useState } from 'react';
import { Play, Pause, Square, Clock, Activity, AlertTriangle } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import * as api from '../api';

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
        <h3>Recent Activity</h3>
        <div className="session-grid">
          {sessions.map(session => (
            <div key={session.id} className="session-card card" onClick={() => onSelectSession(session.id)}>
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
      `}</style>
    </div>
  );
};

export default Dashboard;
