import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Terminal, List, Play, Pause, Square, Settings, Activity, CheckCircle2, Clock, Trash2, Key, Loader2, AlertTriangle, Sliders, Wifi, WifiOff } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import * as api from './api';
import Dashboard from './components/Dashboard';
import SessionDetail from './components/SessionDetail';
import NewSession from './components/NewSession';
import ConfigEditor from './components/ConfigEditor';
import ApiKeysModal from './components/ApiKeysModal';
import SettingsPage from './components/SettingsPage';
import MetasploitPanel from './components/MetasploitPanel';

// Health check polling interval (30 seconds per spec)
const HEALTH_CHECK_INTERVAL = 30000;

// Connectivity status indicator component
const ConnectivityIndicator = ({ isConnected, isChecking }) => {
  const getStatusText = () => {
    if (isChecking) return 'Checking...';
    return isConnected ? 'API Connected' : 'API Offline';
  };

  return (
    <div
      className={`connectivity-indicator ${isConnected ? 'connected' : 'disconnected'}`}
      title={getStatusText()}
      aria-label={getStatusText()}
    >
      {isChecking ? (
        <Loader2 size={14} className="spin" />
      ) : isConnected ? (
        <Wifi size={14} />
      ) : (
        <WifiOff size={14} />
      )}
      <span className="status-text">{isConnected ? 'Connected' : 'Offline'}</span>
      <style jsx>{`
        .connectivity-indicator {
          display: flex;
          align-items: center;
          gap: 6px;
          padding: 0.35rem 0.75rem;
          border-radius: var(--radius-sm);
          font-size: 0.75rem;
          font-weight: 500;
          transition: all 0.2s ease;
        }
        .connectivity-indicator.connected {
          background: rgba(16, 185, 129, 0.15);
          color: var(--success);
          border: 1px solid rgba(16, 185, 129, 0.3);
        }
        .connectivity-indicator.disconnected {
          background: rgba(239, 68, 68, 0.15);
          color: var(--error);
          border: 1px solid rgba(239, 68, 68, 0.3);
        }
        .status-text {
          display: none;
        }
        @media (min-width: 640px) {
          .status-text {
            display: inline;
          }
        }
      `}</style>
    </div>
  );
};

// Stop confirmation dialog component
const StopConfirmDialog = ({ isOpen, onClose, onConfirm, sessionId }) => {
  const cancelRef = useRef(null);

  useEffect(() => {
    if (isOpen) {
      // Small timeout to ensure element is in DOM and transition started
      const timer = setTimeout(() => {
        cancelRef.current?.focus();
      }, 50);
      return () => clearTimeout(timer);
    }
  }, [isOpen]);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    if (isOpen) {
      window.addEventListener('keydown', handleKeyDown);
    }
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div className="dialog-overlay" onClick={onClose}>
      <motion.div
        className="dialog-content glass"
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.95 }}
        onClick={e => e.stopPropagation()}
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="stop-dialog-title"
        aria-describedby="stop-dialog-desc"
      >
        <div className="dialog-header">
          <AlertTriangle size={24} className="text-warning" />
          <h3 id="stop-dialog-title">Stop Session?</h3>
        </div>
        <p className="dialog-message" id="stop-dialog-desc">
          Are you sure you want to stop session <strong>{sessionId}</strong>?
          This will terminate all running instances and cannot be undone.
        </p>
        <div className="dialog-actions">
          <button
            className="btn btn-secondary"
            onClick={onClose}
            ref={cancelRef}
          >
            Cancel
          </button>
          <button className="btn btn-danger" onClick={onConfirm}>
            <Square size={16} />
            <span>Stop Session</span>
          </button>
        </div>
      </motion.div>
      <style jsx>{`
        .dialog-overlay {
          position: fixed;
          inset: 0;
          background: rgba(0, 0, 0, 0.7);
          display: flex;
          align-items: center;
          justify-content: center;
          z-index: 100;
        }
        .dialog-content {
          background: var(--bg-secondary);
          border-radius: var(--radius-lg);
          padding: 1.5rem;
          max-width: 400px;
          width: 90%;
          border: 1px solid var(--border-color);
        }
        .dialog-header {
          display: flex;
          align-items: center;
          gap: 12px;
          margin-bottom: 1rem;
        }
        .dialog-header h3 {
          font-size: 1.1rem;
          font-weight: 600;
        }
        .text-warning {
          color: var(--warning);
        }
        .dialog-message {
          font-size: 0.9rem;
          color: var(--text-secondary);
          line-height: 1.5;
          margin-bottom: 1.5rem;
        }
        .dialog-actions {
          display: flex;
          justify-content: flex-end;
          gap: 12px;
        }
      `}</style>
    </div>
  );
};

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
  const [showStopDialog, setShowStopDialog] = useState(false);
  const [isPaused, setIsPaused] = useState(false);

  // Connectivity state
  const [isConnected, setIsConnected] = useState(true);
  const [isCheckingHealth, setIsCheckingHealth] = useState(true);
  const healthIntervalRef = useRef(null);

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

  // Health check for API connectivity
  const checkHealthStatus = useCallback(async () => {
    setIsCheckingHealth(true);
    try {
      const result = await api.checkHealth();
      setIsConnected(result.healthy);
    } catch {
      setIsConnected(false);
    } finally {
      setIsCheckingHealth(false);
    }
  }, []);

  // Health check polling (30 second interval)
  useEffect(() => {
    // Initial health check
    checkHealthStatus();

    // Set up polling interval
    healthIntervalRef.current = setInterval(checkHealthStatus, HEALTH_CHECK_INTERVAL);

    return () => {
      if (healthIntervalRef.current) {
        clearInterval(healthIntervalRef.current);
      }
    };
  }, [checkHealthStatus]);

  if (loading) return <div className="loading">Loading Panoptes...</div>;

  return (
    <div className="app-container">
      <aside className="sidebar glass">
        <div className="sidebar-header">
          <Terminal size={24} className="accent" />
          <h1>Panoptes</h1>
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
          <SidebarItem
            icon={Sliders}
            label="Settings"
            active={activeTab === 'settings'}
            onClick={() => { setSelectedSessionId(null); setActiveTab('settings'); }}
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
              <div className="session-controls">
                {isPaused ? (
                  <button
                    className="btn-control btn-play"
                    onClick={async () => {
                      await api.resumeSession(selectedSessionId);
                      setIsPaused(false);
                      refreshSessions();
                    }}
                    title="Resume Session"
                    aria-label="Resume session"
                  >
                    <Play size={20} />
                  </button>
                ) : (
                  <button
                    className="btn-control btn-pause"
                    onClick={async () => {
                      await api.pauseSession(selectedSessionId);
                      setIsPaused(true);
                      refreshSessions();
                    }}
                    title="Pause Session"
                    aria-label="Pause session"
                  >
                    <Pause size={20} />
                  </button>
                )}
                <button
                  className="btn-control btn-stop"
                  onClick={() => setShowStopDialog(true)}
                  title="Stop Session"
                  aria-label="Stop session"
                >
                  <Square size={20} />
                </button>
              </div>
            )}
            <ConnectivityIndicator isConnected={isConnected} isChecking={isCheckingHealth} />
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

            {activeTab === 'settings' && (
               <motion.div
                key="settings"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
               >
                 <SettingsPage />
               </motion.div>
            )}

            {activeTab === 'metasploit' && (
               <motion.div
                key="metasploit"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
               >
                 <MetasploitPanel />
               </motion.div>
            )}
          </AnimatePresence>
        </div>

        <ApiKeysModal isOpen={showKeysModal} onClose={() => setShowKeysModal(false)} />

        <AnimatePresence>
          {showStopDialog && (
            <StopConfirmDialog
              isOpen={showStopDialog}
              sessionId={selectedSessionId}
              onClose={() => setShowStopDialog(false)}
              onConfirm={async () => {
                await api.stopSession(selectedSessionId);
                setShowStopDialog(false);
                setIsPaused(false);
                refreshSessions();
              }}
            />
          )}
        </AnimatePresence>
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
          align-items: center;
          gap: 1rem;
          flex-shrink: 0;
        }

        .session-controls {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-right: 1rem;
        }

        .btn-control {
          width: 40px;
          height: 40px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          border: 2px solid var(--border-color);
          background: var(--bg-tertiary);
          color: var(--text-secondary);
          transition: all 0.2s ease;
          cursor: pointer;
        }

        .btn-control:hover {
          transform: scale(1.05);
        }

        .btn-control:active {
          transform: scale(0.95);
        }

        .btn-play {
          border-color: var(--success);
          color: var(--success);
        }

        .btn-play:hover {
          background: rgba(16, 185, 129, 0.15);
          box-shadow: 0 0 12px rgba(16, 185, 129, 0.3);
        }

        .btn-pause {
          border-color: var(--warning);
          color: var(--warning);
        }

        .btn-pause:hover {
          background: rgba(245, 158, 11, 0.15);
          box-shadow: 0 0 12px rgba(245, 158, 11, 0.3);
        }

        .btn-stop {
          border-color: var(--error);
          color: var(--error);
        }

        .btn-stop:hover {
          background: rgba(239, 68, 68, 0.15);
          box-shadow: 0 0 12px rgba(239, 68, 68, 0.3);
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

        .btn-secondary {
          background: var(--bg-tertiary);
          color: var(--text-primary);
          border: 1px solid var(--border-color);
        }

        .btn-secondary:hover {
          background: rgba(255, 255, 255, 0.1);
        }

        .btn-danger {
          background: var(--error);
          color: white;
          display: flex;
          align-items: center;
          gap: 8px;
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
