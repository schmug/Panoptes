import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Terminal, List, Play, StopCircle, Settings, Activity, CheckCircle2, Clock, Trash2, Key, Loader2 } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import * as api from './api';
import Dashboard from './components/Dashboard';
import SessionDetail from './components/SessionDetail';
import NewSession from './components/NewSession';
import ConfigEditor from './components/ConfigEditor';
import ApiKeysModal from './components/ApiKeysModal';

// Adaptive polling: start at 10s, back off to 30s if no changes, reset on activity
// Using 10s minimum to balance responsiveness with server load - a full WebSocket
// implementation would be ideal for real-time updates (see issue #39)
const MIN_POLL_INTERVAL = 10000;
const MAX_POLL_INTERVAL = 30000;
const BACKOFF_MULTIPLIER = 1.5;

const SidebarItem = ({ icon: SidebarIcon, label, active, onClick, onDelete }) => {
  const [isDeleting, setIsDeleting] = useState(false);

  const handleDelete = async (e) => {
    e.stopPropagation();
    if (isDeleting) return;

    setIsDeleting(true);
    try {
      await onDelete();
    } catch (err) {
      console.error("Delete failed", err);
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className={`sidebar-item-row ${active ? 'active' : ''}`}>
      <button
          onClick={onClick}
          className="sidebar-item"
      >
          <SidebarIcon size={18} />
          <span>{label}</span>
      </button>
      {onDelete && (
          <button
            className="btn-icon delete-btn"
            onClick={handleDelete}
            title="Delete Session Data"
            aria-label={`Delete session ${label}`}
            disabled={isDeleting}
          >
              {isDeleting ? <Loader2 size={14} className="spin" /> : <Trash2 size={14} />}
          </button>
      )}
    </div>
  );
};

const App = () => {
  const [sessions, setSessions] = useState([]);
  const [selectedSessionId, setSelectedSessionId] = useState(null);
  const [activeTab, setActiveTab] = useState('dashboard');
  const [loading, setLoading] = useState(true);
  const [showKeysModal, setShowKeysModal] = useState(false);

  // Adaptive polling state
  const pollIntervalRef = useRef(MIN_POLL_INTERVAL);
  const lastSessionsRef = useRef(null);
  const timeoutRef = useRef(null);

  const refreshSessions = useCallback(async () => {
    try {
      const data = await api.listSessions();

      // Check if sessions have changed to adjust polling interval
      const dataStr = JSON.stringify(data);
      const lastStr = lastSessionsRef.current;

      if (lastStr === dataStr) {
        // No changes - back off polling interval
        pollIntervalRef.current = Math.min(
          pollIntervalRef.current * BACKOFF_MULTIPLIER,
          MAX_POLL_INTERVAL
        );
      } else {
        // Changes detected - reset to fast polling
        pollIntervalRef.current = MIN_POLL_INTERVAL;
        lastSessionsRef.current = dataStr;
      }

      setSessions(data);
    } catch (err) {
      console.error("Failed to fetch sessions", err);
    } finally {
      setLoading(false);
    }
  }, []);

  // Schedule next poll with adaptive interval
  const schedulePoll = useCallback(() => {
    timeoutRef.current = setTimeout(() => {
      refreshSessions().then(schedulePoll);
    }, pollIntervalRef.current);
  }, [refreshSessions]);

  useEffect(() => {
    refreshSessions().then(schedulePoll);
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
    };
  }, [refreshSessions, schedulePoll]);

  // Reset to fast polling when user interacts (e.g., selects a session)
  const resetPolling = useCallback(() => {
    pollIntervalRef.current = MIN_POLL_INTERVAL;
  }, []);

  if (loading) return <div className="loading">Loading Supervisor...</div>;

  return (
    <div className="app-container">
      <aside className="sidebar glass">
        <div className="sidebar-header">
          <Terminal size={24} className="accent" />
          <h1>Supervisor</h1>
        </div>
        
        <nav className="sidebar-nav">
          <SidebarItem
            icon={Activity}
            label="Overview"
            active={activeTab === 'dashboard' && !selectedSessionId}
            onClick={() => { setSelectedSessionId(null); setActiveTab('dashboard'); resetPolling(); }}
          />
          <SidebarItem
            icon={Settings}
            label="Configurations"
            active={activeTab === 'configs'}
            onClick={() => { setSelectedSessionId(null); setActiveTab('configs'); }}
          />
          <SidebarItem 
            icon={Key} 
            label="API Keys" 
            active={showKeysModal} 
            onClick={() => setShowKeysModal(true)} 
          />
          
          <div className="sidebar-section">
            <span className="section-label">Active Sessions</span>
            {sessions.filter(s => s.status === 'active').map(s => (
              <SidebarItem
                key={s.id}
                icon={Play}
                label={s.id}
                active={selectedSessionId === s.id}
                onClick={() => { setSelectedSessionId(s.id); setActiveTab('session'); resetPolling(); }}
                onDelete={async () => {
                  if (confirm(`Stop and DELETE all data for session ${s.id}?`)) {
                    await api.deleteSession(s.id);
                    if (selectedSessionId === s.id) {
                        setSelectedSessionId(null);
                        setActiveTab('dashboard');
                    }
                    resetPolling();
                    refreshSessions();
                  }
                }}
              />
            ))}
          </div>

          <div className="sidebar-section">
            <span className="section-label">History</span>
            {sessions.filter(s => s.status !== 'active').map(s => (
              <SidebarItem
                key={s.id}
                icon={Clock}
                label={s.id}
                active={selectedSessionId === s.id}
                onClick={() => { setSelectedSessionId(s.id); setActiveTab('session'); resetPolling(); }}
                onDelete={async () => {
                  if (confirm(`Permanently DELETE all logs and data for session ${s.id}?`)) {
                    await api.deleteSession(s.id);
                    if (selectedSessionId === s.id) {
                        setSelectedSessionId(null);
                        setActiveTab('dashboard');
                    }
                    resetPolling();
                    refreshSessions();
                  }
                }}
              />
            ))}
          </div>
        </nav>
      </aside>

      <main className="main-content">
        <header className="main-header glass">
          <div className="header-left">
            <h2>{selectedSessionId ? `Session: ${selectedSessionId}` : 'All Sessions'}</h2>
          </div>
          <div className="header-right">
            {selectedSessionId && sessions.find(s => s.id === selectedSessionId)?.status === 'active' && (
              <button 
                className="btn btn-danger mr-2" 
                onClick={async () => {
                  if (confirm("Stop this session?")) {
                    await api.stopSession(selectedSessionId);
                    refreshSessions();
                  }
                }}
              >
                <StopCircle size={16} />
                <span>Stop Session</span>
              </button>
            )}
             <button className="btn btn-primary" onClick={() => setActiveTab('new_session')}>
               <Play size={16} />
               <span>New Session</span>
             </button>
          </div>
        </header>

        <div className="content-area">
          <AnimatePresence mode="wait">
            {activeTab === 'dashboard' && !selectedSessionId && (
              <motion.div 
                key="dashboard"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
              >
                <Dashboard sessions={sessions} onSelectSession={(id) => { setSelectedSessionId(id); setActiveTab('session'); }} />
              </motion.div>
            )}

            {selectedSessionId && (
              <motion.div 
                key="session"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
              >
                <SessionDetail sessionId={selectedSessionId} />
              </motion.div>
            )}

            {activeTab === 'new_session' && (
               <motion.div 
                key="new_session"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
               >
                 <NewSession onStart={(id) => { setSelectedSessionId(id); setActiveTab('session'); refreshSessions(); }} />
               </motion.div>
            )}

            {activeTab === 'configs' && (
               <motion.div 
                key="configs"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                style={{ height: '100%' }}
               >
                 <ConfigEditor />
               </motion.div>
            )}
          </AnimatePresence>
        </div>

        <ApiKeysModal isOpen={showKeysModal} onClose={() => setShowKeysModal(false)} />
      </main>

      <style jsx>{`
        .app-container {
          display: flex;
          height: 100vh;
          width: 100%;
          max-width: 100%;
          overflow: hidden;
          background: var(--bg-primary);
        }

        .sidebar {
          width: 260px;
          min-width: 260px;
          height: 100%;
          border-right: 1px solid var(--border-color);
          display: flex;
          flex-direction: column;
          z-index: 10;
          flex-shrink: 0;
        }

        .sidebar-header {
          padding: 2rem 1.5rem;
          display: flex;
          align-items: center;
          gap: 12px;
        }

        .sidebar-header h1 {
          font-size: 1.25rem;
          font-weight: 700;
          letter-spacing: -0.025em;
        }

        .accent {
          color: var(--accent-primary);
        }

        .sidebar-nav {
          flex: 1;
          padding: 0 0.75rem;
          overflow-y: auto;
        }

        .sidebar-item {
          display: flex;
          align-items: center;
          gap: 12px;
          width: 100%;
          padding: 0.75rem 1rem;
          border-radius: var(--radius-md);
          margin-bottom: 4px;
          font-size: 0.9rem;
          font-weight: 500;
          color: var(--text-secondary);
          transition: all 0.2s ease;
        }

        .sidebar-item:hover {
          background: rgba(255, 255, 255, 0.05);
          color: var(--text-primary);
        }

        .sidebar-item.active {
          background: rgba(59, 130, 246, 0.1);
          color: var(--accent-primary);
        }

        .sidebar-section {
          margin-top: 2rem;
        }

        .section-label {
          display: block;
          padding: 0 1rem 0.5rem;
          font-size: 0.7rem;
          text-transform: uppercase;
          letter-spacing: 0.05em;
          color: var(--text-muted);
          font-weight: 700;
        }

        .main-content {
          flex: 1;
          display: flex;
          flex-direction: column;
          height: 100%;
          overflow: hidden;
          min-width: 0;
        }

        .main-header {
          min-height: 64px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 0 1.5rem;
          border-bottom: 1px solid var(--border-color);
          z-index: 5;
          gap: 1rem;
          flex-wrap: wrap;
        }

        .main-header h2 {
          font-size: 1.1rem;
          font-weight: 600;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          min-width: 0;
        }

        .header-right {
          display: flex;
          gap: 0.5rem;
          flex-shrink: 0;
        }

        .content-area {
          flex: 1;
          padding: 1.5rem;
          overflow-y: auto;
          overflow-x: hidden;
        }

        .btn {
          display: flex;
          align-items: center;
          gap: 8px;
          padding: 0.5rem 1rem;
          border-radius: var(--radius-sm);
          font-size: 0.9rem;
          font-weight: 500;
          transition: all 0.2s ease;
          white-space: nowrap;
        }

        .btn-primary {
          background: var(--accent-primary);
          color: white;
        }

        .btn-primary:hover {
          background: var(--accent-secondary);
          box-shadow: 0 0 15px var(--accent-glow);
        }

        .btn-danger {
          background: var(--error);
          color: white;
        }

        .btn-danger:hover {
          opacity: 0.9;
        }

        .mr-2 {
          margin-right: 0.5rem;
        }

        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        .spin {
          animation: spin 1s linear infinite;
        }

        /* Mobile responsive */
        @media (max-width: 768px) {
          .app-container {
            flex-direction: column;
          }

          .sidebar {
            width: 100%;
            min-width: 100%;
            height: auto;
            max-height: 40vh;
            border-right: none;
            border-bottom: 1px solid var(--border-color);
          }

          .sidebar-header {
            padding: 1rem 1.5rem;
          }

          .sidebar-nav {
            padding: 0 0.75rem 0.75rem;
          }

          .sidebar-section {
            margin-top: 1rem;
          }

          .main-header {
            padding: 0.75rem 1rem;
            min-height: auto;
          }

          .main-header h2 {
            font-size: 1rem;
          }

          .content-area {
            padding: 1rem;
          }

          .btn span {
            display: none;
          }

          .btn {
            padding: 0.5rem;
          }
        }
      `}</style>
    </div>
  );
};

// Placeholder Components removed, now using imports

export default App;
