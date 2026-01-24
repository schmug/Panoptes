import React, { useState, useEffect, useCallback, useRef, useMemo } from 'react';
import { Terminal, Search, Filter, ChevronDown, ChevronUp, X } from 'lucide-react';
import { useVirtualizer } from '@tanstack/react-virtual';
import * as api from '../api';

const SEVERITY_LEVELS = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'];

const SEVERITY_COLORS = {
  DEBUG: '#6b7280',    // gray
  INFO: '#3b82f6',     // blue
  WARNING: '#f59e0b',  // orange/yellow
  ERROR: '#ef4444',    // red
  CRITICAL: '#dc2626', // dark red
};

/**
 * Parse a log line to extract severity level and components
 * Expected format: "2024-01-15 10:30:45 - module - LEVEL - message"
 * or: "[LEVEL] message" or "LEVEL: message"
 */
function parseLogLine(line) {
  // Try common log formats
  // Format 1: "timestamp - module - LEVEL - message"
  const dashFormat = line.match(/^(.+?) - (.+?) - (DEBUG|INFO|WARNING|ERROR|CRITICAL) - (.+)$/i);
  if (dashFormat) {
    return {
      timestamp: dashFormat[1],
      module: dashFormat[2],
      level: dashFormat[3].toUpperCase(),
      message: dashFormat[4],
      raw: line,
    };
  }

  // Format 2: "[LEVEL] message"
  const bracketFormat = line.match(/^\[(DEBUG|INFO|WARNING|ERROR|CRITICAL)\]\s*(.+)$/i);
  if (bracketFormat) {
    return {
      level: bracketFormat[1].toUpperCase(),
      message: bracketFormat[2],
      raw: line,
    };
  }

  // Format 3: "LEVEL: message"
  const colonFormat = line.match(/^(DEBUG|INFO|WARNING|ERROR|CRITICAL):\s*(.+)$/i);
  if (colonFormat) {
    return {
      level: colonFormat[1].toUpperCase(),
      message: colonFormat[2],
      raw: line,
    };
  }

  // Format 4: Check if level appears anywhere in the line
  for (const level of SEVERITY_LEVELS) {
    if (line.toUpperCase().includes(level)) {
      return {
        level,
        message: line,
        raw: line,
      };
    }
  }

  // Default: treat as INFO
  return {
    level: 'INFO',
    message: line,
    raw: line,
  };
}

/**
 * Collapsible log viewer panel with real-time updates, filtering by severity level, and search
 * Polls logs every 5 seconds and provides auto-scroll functionality
 * @param {Object} props - Component props
 * @param {string} props.sessionId - ID of the session to fetch logs for
 * @returns {JSX.Element} Log panel component with filtering and search controls
 */
const LogPanel = ({ sessionId }) => {
  // Optimization: Store parsed logs and a pending buffer instead of full string
  // This avoids O(N) re-parsing of the entire history on every update
  const [finalizedLogs, setFinalizedLogs] = useState([]);
  const [pendingLog, setPendingLog] = useState('');

  const [searchText, setSearchText] = useState('');
  const [selectedLevels, setSelectedLevels] = useState(new Set(SEVERITY_LEVELS));
  const [expanded, setExpanded] = useState(true);
  const [autoScroll, setAutoScroll] = useState(true);
  const [offset, setOffset] = useState(null);
  const scrollRef = useRef(null);
  const isMountedRef = useRef(true);
  const pendingLogRef = useRef(''); // Ref for atomic updates in fetchLogs

  // Reset logs when session changes
  useEffect(() => {
    setFinalizedLogs([]);
    setPendingLog('');
    pendingLogRef.current = '';
    setOffset(null);
  }, [sessionId]);

  // Fetch logs from API with offset-based streaming
  const fetchLogs = useCallback(async () => {
    try {
      const data = await api.getSessionLogs(sessionId, 500, offset);

      if (!isMountedRef.current) return;

      if (offset === null) {
        // Initial fetch or reset
        // Treat everything as new data
        const fullText = data.logs || '';
        const parts = fullText.split('\n');

        // If the data ends with \n, the last part is empty.
        // All previous parts are finalized lines.
        // If data does not end with \n, the last part is pending.

        let newFinalized = [];
        let newPending = '';

        if (parts.length > 0) {
          newPending = parts[parts.length - 1];
          newFinalized = parts.slice(0, parts.length - 1);
        }

        const parsedFinalized = newFinalized
          .filter(line => line.trim())
          .map((line, idx) => ({
            id: idx, // Initial IDs start at 0
            ...parseLogLine(line),
          }));

        setFinalizedLogs(parsedFinalized);
        setPendingLog(newPending);
        pendingLogRef.current = newPending;

      } else if (data.logs) {
        // Incremental fetch
        const currentBuffer = pendingLogRef.current;
        const combined = currentBuffer + data.logs;
        const parts = combined.split('\n');

        let newFinalized = [];
        let newPending = '';

        if (parts.length > 0) {
          newPending = parts[parts.length - 1];
          newFinalized = parts.slice(0, parts.length - 1);
        }

        if (newFinalized.length > 0) {
          setFinalizedLogs(prev => {
            const startId = prev.length;
            const parsedNew = newFinalized
              .filter(line => line.trim())
              .map((line, idx) => ({
                id: startId + idx,
                ...parseLogLine(line),
              }));
            return [...prev, ...parsedNew];
          });
        }

        setPendingLog(newPending);
        pendingLogRef.current = newPending;
      }

      // Update offset for next fetch
      if (data.offset !== undefined) {
        setOffset(data.offset);
      }

    } catch (err) {
      if (isMountedRef.current) {
        console.error('Failed to fetch logs', err);
      }
    }
  }, [sessionId, offset]);

  // Clear accumulated logs
  const clearLogs = useCallback(() => {
    setFinalizedLogs([]);
    setPendingLog('');
    pendingLogRef.current = '';
    setOffset(null);
  }, []);

  // Set up polling
  useEffect(() => {
    isMountedRef.current = true;
    const interval = setInterval(() => {
      void fetchLogs();
    }, 5000);

    // Initial fetch via interval callback pattern
    const timer = setTimeout(() => {
        void fetchLogs();
    }, 0);

    return () => {
      isMountedRef.current = false;
      clearTimeout(timer);
      clearInterval(interval);
    };
  }, [fetchLogs]);

  // Combine finalized logs and pending log for display
  const parsedLogs = useMemo(() => {
    const pending = pendingLog.trim()
      ? [{
          id: finalizedLogs.length,
          ...parseLogLine(pendingLog)
        }]
      : [];

    // Adjust IDs for pending log (it comes after finalized logs)
    // Actually, finalizedLogs.length is the correct ID if 0-based index is used.

    return [...finalizedLogs, ...pending];
  }, [finalizedLogs, pendingLog]);

  // Auto-scroll to bottom when new logs arrive
  useEffect(() => {
    if (autoScroll && scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [parsedLogs, autoScroll]);

  // Filter logs based on selected levels and search text
  const filteredLogs = parsedLogs.filter(log => {
    // Check severity level
    if (!selectedLevels.has(log.level)) {
      return false;
    }
    // Check search text
    if (searchText && !log.raw.toLowerCase().includes(searchText.toLowerCase())) {
      return false;
    }
    return true;
  });

  // Set up virtualizer for efficient rendering of large log lists
  const virtualizer = useVirtualizer({
    count: filteredLogs.length,
    getScrollElement: () => scrollRef.current,
    estimateSize: () => 28, // Approximate height of each log entry in pixels
    overscan: 5, // Render 5 extra items above/below viewport for smoother scrolling
  });

  // Toggle a severity level
  const toggleLevel = (level) => {
    setSelectedLevels(prev => {
      const next = new Set(prev);
      if (next.has(level)) {
        next.delete(level);
      } else {
        next.add(level);
      }
      return next;
    });
  };

  // Select all / clear all levels
  const selectAllLevels = () => setSelectedLevels(new Set(SEVERITY_LEVELS));
  const clearAllLevels = () => setSelectedLevels(new Set());

  // Count logs by level
  const levelCounts = parsedLogs.reduce((acc, log) => {
    acc[log.level] = (acc[log.level] || 0) + 1;
    return acc;
  }, {});

  return (
    <div className="log-panel">
      <div className="panel-header" onClick={() => setExpanded(!expanded)}>
        <div className="header-left">
          <Terminal size={18} />
          <h3>Log Viewer</h3>
          <span className="log-count">{filteredLogs.length} / {parsedLogs.length}</span>
        </div>
        <button className="expand-btn">
          {expanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
        </button>
      </div>

      {expanded && (
        <div className="panel-content">
          {/* Search and filter controls */}
          <div className="controls">
            <div className="search-box">
              <Search size={14} />
              <input
                type="text"
                placeholder="Search logs..."
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
              />
              {searchText && (
                <button className="clear-btn" onClick={() => setSearchText('')}>
                  <X size={14} />
                </button>
              )}
            </div>

            <div className="filter-group">
              <Filter size={14} />
              <div className="level-filters">
                {SEVERITY_LEVELS.map(level => (
                  <button
                    key={level}
                    className={`level-btn ${selectedLevels.has(level) ? 'active' : ''}`}
                    onClick={() => toggleLevel(level)}
                    style={{
                      '--level-color': SEVERITY_COLORS[level],
                    }}
                  >
                    {level}
                    {levelCounts[level] > 0 && (
                      <span className="level-count">{levelCounts[level]}</span>
                    )}
                  </button>
                ))}
              </div>
              <div className="filter-actions">
                <button className="btn-text" onClick={selectAllLevels}>All</button>
                <button className="btn-text" onClick={clearAllLevels}>None</button>
              </div>
            </div>
          </div>

          {/* Log content */}
          <div className="log-container" ref={scrollRef}>
            {filteredLogs.length > 0 ? (
              <div
                style={{
                  height: `${virtualizer.getTotalSize()}px`,
                  width: '100%',
                  position: 'relative',
                }}
              >
                {virtualizer.getVirtualItems().map(virtualItem => {
                  const log = filteredLogs[virtualItem.index];
                  return (
                    <div
                      key={virtualItem.key}
                      className="log-entry"
                      style={{
                        '--level-color': SEVERITY_COLORS[log.level],
                        position: 'absolute',
                        top: 0,
                        left: 0,
                        width: '100%',
                        transform: `translateY(${virtualItem.start}px)`,
                      }}
                      data-index={virtualItem.index}
                    >
                      <span className="log-level">{log.level}</span>
                      {log.timestamp && <span className="log-timestamp">{log.timestamp}</span>}
                      {log.module && <span className="log-module">{log.module}</span>}
                      <span className="log-message">{log.message}</span>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="empty-state">
                {parsedLogs.length === 0 ? 'No logs available' : 'No logs match filters'}
              </div>
            )}
          </div>

          {/* Footer with auto-scroll toggle */}
          <div className="panel-footer">
            <label className="auto-scroll-toggle">
              <input
                type="checkbox"
                checked={autoScroll}
                onChange={(e) => setAutoScroll(e.target.checked)}
              />
              <span>Auto-scroll</span>
            </label>
            <button className="btn-text" onClick={clearLogs}>
              Clear Logs
            </button>
            <span className="update-hint">Updates every 5s</span>
          </div>
        </div>
      )}

      <style jsx>{`
        .log-panel {
          background: var(--bg-secondary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-md);
          overflow: hidden;
        }

        .panel-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 12px 16px;
          background: var(--bg-tertiary);
          cursor: pointer;
          user-select: none;
        }

        .panel-header:hover {
          background: rgba(255, 255, 255, 0.05);
        }

        .header-left {
          display: flex;
          align-items: center;
          gap: 10px;
        }

        .header-left h3 {
          font-size: 1rem;
          font-weight: 600;
          margin: 0;
        }

        .log-count {
          font-size: 0.75rem;
          color: var(--text-muted);
          padding: 2px 8px;
          background: rgba(255, 255, 255, 0.05);
          border-radius: 99px;
        }

        .expand-btn {
          color: var(--text-muted);
          padding: 4px;
          background: none;
          border: none;
          cursor: pointer;
        }

        .panel-content {
          display: flex;
          flex-direction: column;
        }

        .controls {
          padding: 12px 16px;
          border-bottom: 1px solid var(--border-color);
          display: flex;
          flex-direction: column;
          gap: 12px;
        }

        .search-box {
          display: flex;
          align-items: center;
          gap: 8px;
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-sm);
          padding: 8px 12px;
        }

        .search-box input {
          flex: 1;
          background: none;
          border: none;
          color: var(--text-primary);
          font-size: 0.875rem;
          outline: none;
        }

        .search-box input::placeholder {
          color: var(--text-muted);
        }

        .clear-btn {
          color: var(--text-muted);
          padding: 2px;
          background: none;
          border: none;
          cursor: pointer;
        }

        .clear-btn:hover {
          color: var(--text-primary);
        }

        .filter-group {
          display: flex;
          align-items: center;
          gap: 12px;
          flex-wrap: wrap;
        }

        .level-filters {
          display: flex;
          gap: 6px;
          flex-wrap: wrap;
        }

        .level-btn {
          font-size: 0.7rem;
          font-weight: 600;
          padding: 4px 8px;
          border-radius: 4px;
          background: rgba(255, 255, 255, 0.05);
          border: 1px solid var(--border-color);
          color: var(--text-muted);
          cursor: pointer;
          transition: all 0.2s;
          display: flex;
          align-items: center;
          gap: 4px;
        }

        .level-btn:hover {
          background: rgba(255, 255, 255, 0.1);
        }

        .level-btn.active {
          background: color-mix(in srgb, var(--level-color) 20%, transparent);
          border-color: var(--level-color);
          color: var(--level-color);
        }

        .level-count {
          font-size: 0.65rem;
          padding: 1px 4px;
          background: rgba(255, 255, 255, 0.1);
          border-radius: 99px;
        }

        .filter-actions {
          display: flex;
          gap: 8px;
          margin-left: auto;
        }

        .btn-text {
          font-size: 0.75rem;
          color: var(--accent-primary);
          background: none;
          border: none;
          cursor: pointer;
          padding: 4px 8px;
        }

        .btn-text:hover {
          text-decoration: underline;
        }

        .log-container {
          height: 350px;
          overflow-y: auto;
          background: #000;
          font-family: 'JetBrains Mono', 'Fira Code', monospace;
        }

        .log-entry {
          display: flex;
          gap: 8px;
          padding: 4px 12px;
          font-size: 0.8rem;
          border-bottom: 1px solid rgba(255, 255, 255, 0.03);
          line-height: 1.4;
        }

        .log-entry:hover {
          background: rgba(255, 255, 255, 0.02);
        }

        .log-level {
          flex-shrink: 0;
          width: 60px;
          font-weight: 600;
          color: var(--level-color);
        }

        .log-timestamp {
          flex-shrink: 0;
          color: var(--text-muted);
          font-size: 0.75rem;
        }

        .log-module {
          flex-shrink: 0;
          color: #888;
          max-width: 150px;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }

        .log-message {
          flex: 1;
          color: #d1d1d1;
          word-break: break-word;
        }

        .empty-state {
          padding: 3rem;
          text-align: center;
          color: var(--text-muted);
          font-size: 0.9rem;
        }

        .panel-footer {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 8px 16px;
          background: var(--bg-tertiary);
          border-top: 1px solid var(--border-color);
          font-size: 0.75rem;
        }

        .auto-scroll-toggle {
          display: flex;
          align-items: center;
          gap: 6px;
          color: var(--text-secondary);
          cursor: pointer;
        }

        .auto-scroll-toggle input {
          cursor: pointer;
        }

        .update-hint {
          color: var(--text-muted);
        }
      `}</style>
    </div>
  );
};

export default LogPanel;
