import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Shield, AlertTriangle, ChevronDown, ChevronRight, Clock, Flag } from 'lucide-react';
import * as api from '../api';

const severityColors = {
  critical: '#ef4444',
  high: '#f97316',
  medium: '#f59e0b',
  low: '#10b981',
  informational: '#6b7280'
};

const sourceColors = {
  nuclei: '#3b82f6',
  metasploit: '#8b5cf6',
  artemis: '#10b981',
  ctf: '#f59e0b'
};

const AggregatedFindingsPanel = ({ sessionId }) => {
  const [findings, setFindings] = useState([]);
  const [counts, setCounts] = useState({ total: 0, ctf: 0, vulnerabilities: 0, bySeverity: {} });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const isMountedRef = useRef(true);

  const fetchFindings = useCallback(async () => {
    try {
      const data = await api.getAggregatedFindings(sessionId);
      if (isMountedRef.current) {
        setFindings(data.findings || []);
        setCounts(data.counts || { total: 0, ctf: 0, vulnerabilities: 0, bySeverity: {} });
        setLoading(false);
        setError(null);
      }
    } catch (err) {
      if (isMountedRef.current) {
        setError(err.message || 'Failed to fetch findings');
        setLoading(false);
      }
    }
  }, [sessionId]);

  useEffect(() => {
    isMountedRef.current = true;
    setTimeout(fetchFindings, 0);
    const interval = setInterval(fetchFindings, 5000);
    return () => {
      isMountedRef.current = false;
      clearInterval(interval);
    };
  }, [fetchFindings]);

  if (loading) {
    return (
      <div className="aggregated-findings-panel">
        <div className="section-header">
          <Shield size={18} />
          <h3>All Findings</h3>
        </div>
        <div className="loading">Loading findings...</div>
        <style jsx>{`
          .aggregated-findings-panel {
            margin-bottom: 1.5rem;
          }
          .section-header {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 1rem;
          }
          .section-header h3 {
            font-size: 1rem;
            font-weight: 600;
          }
          .loading {
            padding: 2rem;
            text-align: center;
            color: var(--text-muted);
            font-size: 0.9rem;
          }
        `}</style>
      </div>
    );
  }

  if (error) {
    return (
      <div className="aggregated-findings-panel">
        <div className="section-header">
          <Shield size={18} />
          <h3>All Findings</h3>
        </div>
        <div className="error-state">
          <p>{error}</p>
          <button onClick={fetchFindings} className="retry-btn">Retry</button>
        </div>
        <style jsx>{`
          .aggregated-findings-panel {
            margin-bottom: 1.5rem;
          }
          .section-header {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 1rem;
          }
          .section-header h3 {
            font-size: 1rem;
            font-weight: 600;
          }
          .error-state {
            padding: 2rem;
            text-align: center;
            color: var(--error);
            font-size: 0.9rem;
            border: 1px dashed var(--error);
            border-radius: var(--radius-md);
          }
          .error-state p {
            margin-bottom: 1rem;
          }
          .retry-btn {
            padding: 8px 16px;
            background: var(--accent-primary);
            color: white;
            border-radius: var(--radius-sm);
            font-size: 0.85rem;
            cursor: pointer;
            transition: opacity 0.2s;
          }
          .retry-btn:hover {
            opacity: 0.9;
          }
        `}</style>
      </div>
    );
  }

  if (counts.total === 0) {
    return (
      <div className="aggregated-findings-panel">
        <div className="section-header">
          <Shield size={18} />
          <h3>All Findings</h3>
        </div>
        <div className="empty-state">No findings yet</div>
        <style jsx>{`
          .aggregated-findings-panel {
            margin-bottom: 1.5rem;
          }
          .section-header {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 1rem;
          }
          .section-header h3 {
            font-size: 1rem;
            font-weight: 600;
          }
          .empty-state {
            padding: 2rem;
            text-align: center;
            color: var(--text-muted);
            font-size: 0.9rem;
            border: 1px dashed var(--border-color);
            border-radius: var(--radius-md);
          }
        `}</style>
      </div>
    );
  }

  return (
    <div className="aggregated-findings-panel">
      <div className="section-header">
        <Shield size={18} />
        <h3>All Findings</h3>
        <span className="count-badge">{counts.total}</span>
      </div>

      <div className="findings-summary">
        {counts.ctf > 0 && (
          <span className="summary-item ctf">
            <Flag size={12} />
            {counts.ctf} CTF
          </span>
        )}
        {counts.vulnerabilities > 0 && (
          <span className="summary-item vuln">
            <AlertTriangle size={12} />
            {counts.vulnerabilities} Vuln
          </span>
        )}
      </div>

      <div className="findings-content card">
        {findings.map((finding, idx) => {
          const severity = finding.severity || 'medium';
          const severityColor = severityColors[severity] || severityColors.medium;
          const source = finding.source || 'artemis';
          const sourceColor = sourceColors[source] || sourceColors.artemis;
          const timestamp = finding.timestamp
            ? new Date(finding.timestamp).toLocaleString()
            : 'Unknown';

          return (
            <div key={finding.id || idx} className="finding-item">
              <div className="finding-header">
                {finding.type === 'ctf' ? (
                  <Flag size={16} style={{ color: sourceColor }} />
                ) : (
                  <AlertTriangle size={16} style={{ color: severityColor }} />
                )}
                <span className="finding-title">{finding.title}</span>
                <span className="source-badge" style={{
                  background: `${sourceColor}20`,
                  color: sourceColor,
                  borderColor: sourceColor
                }}>
                  {source.toUpperCase()}
                </span>
                <span className="severity-badge" style={{
                  background: `${severityColor}20`,
                  color: severityColor,
                  borderColor: severityColor
                }}>
                  {severity.toUpperCase()}
                </span>
              </div>
              <div className="finding-meta">
                {finding.target && (
                  <span className="meta-item">Target: {finding.target}</span>
                )}
                <span className="meta-item">
                  <Clock size={12} />
                  {timestamp}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      <style jsx>{`
        .aggregated-findings-panel {
          margin-bottom: 1.5rem;
        }
        .section-header {
          display: flex;
          align-items: center;
          gap: 10px;
          margin-bottom: 1rem;
        }
        .section-header h3 {
          font-size: 1rem;
          font-weight: 600;
        }
        .count-badge {
          background: var(--accent-primary);
          color: white;
          font-size: 0.7rem;
          font-weight: 700;
          padding: 2px 8px;
          border-radius: 99px;
        }
        .findings-summary {
          display: flex;
          gap: 8px;
          margin-bottom: 12px;
        }
        .summary-item {
          display: flex;
          align-items: center;
          gap: 4px;
          font-size: 0.75rem;
          padding: 4px 8px;
          border-radius: var(--radius-sm);
        }
        .summary-item.ctf {
          background: rgba(245, 158, 11, 0.1);
          color: #f59e0b;
        }
        .summary-item.vuln {
          background: rgba(239, 68, 68, 0.1);
          color: #ef4444;
        }
        .findings-content {
          max-height: 400px;
          overflow-y: auto;
        }
        .finding-item {
          background: rgba(255, 255, 255, 0.02);
          border: 1px solid rgba(255, 255, 255, 0.05);
          border-radius: var(--radius-sm);
          padding: 12px;
          margin-bottom: 8px;
        }
        .finding-item:last-child {
          margin-bottom: 0;
        }
        .finding-header {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-bottom: 8px;
        }
        .finding-title {
          flex: 1;
          font-weight: 500;
          font-size: 0.9rem;
        }
        .source-badge, .severity-badge {
          font-size: 0.6rem;
          font-weight: 700;
          padding: 2px 6px;
          border-radius: 99px;
          border: 1px solid;
        }
        .finding-meta {
          display: flex;
          flex-wrap: wrap;
          gap: 12px;
          font-size: 0.75rem;
          color: var(--text-muted);
        }
        .meta-item {
          display: flex;
          align-items: center;
          gap: 4px;
        }
      `}</style>
    </div>
  );
};

export default AggregatedFindingsPanel;
