import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Flag, Shield, AlertTriangle, ChevronDown, ChevronRight, Clock } from 'lucide-react';
import * as api from '../api';
import SkeletonLoader from './SkeletonLoader';

/**
 * Displays a single CTF flag submission with challenge name, flag, and timestamp.
 * @param {Object} props - Component props
 * @param {string} props.challengeName - Name of the CTF challenge
 * @param {Object} props.submission - Submission data
 * @param {string} props.submission.flag - The submitted flag value
 * @param {string} [props.submission.submitted_at] - Timestamp of submission
 * @returns {JSX.Element} CTF submission card
 */
const CtfSubmission = ({ challengeName, submission }) => {
  const submittedAt = submission.submitted_at
    ? new Date(submission.submitted_at).toLocaleString()
    : 'Unknown';

  return (
    <div className="ctf-submission">
      <div className="ctf-header">
        <Flag size={14} className="ctf-icon" />
        <span className="challenge-name">{challengeName}</span>
      </div>
      <div className="flag-value">{submission.flag}</div>
      <div className="submission-time">
        <Clock size={12} />
        <span>{submittedAt}</span>
      </div>
      <style jsx>{`
        .ctf-submission {
          background: rgba(16, 185, 129, 0.1);
          border: 1px solid rgba(16, 185, 129, 0.3);
          border-radius: var(--radius-sm);
          padding: 12px;
          margin-bottom: 8px;
        }
        .ctf-header {
          display: flex;
          align-items: center;
          gap: 8px;
          margin-bottom: 8px;
        }
        .ctf-icon { color: var(--success); }
        .challenge-name {
          font-weight: 600;
          font-size: 0.9rem;
        }
        .flag-value {
          font-family: 'JetBrains Mono', 'Fira Code', monospace;
          font-size: 0.85rem;
          background: rgba(0, 0, 0, 0.3);
          padding: 8px 12px;
          border-radius: 4px;
          word-break: break-all;
          margin-bottom: 8px;
        }
        .submission-time {
          display: flex;
          align-items: center;
          gap: 6px;
          font-size: 0.75rem;
          color: var(--text-muted);
        }
      `}</style>
    </div>
  );
};

/**
 * Displays a vulnerability with expandable details including severity, description, and impact.
 * @param {Object} props - Component props
 * @param {Object} props.entry - Vulnerability entry
 * @param {Object} props.entry.vulnerability - Vulnerability details
 * @param {string} props.entry.vulnerability.title - Vulnerability title
 * @param {string} [props.entry.vulnerability.severity] - Severity level (critical, high, medium, low, informational)
 * @param {string} [props.entry.vulnerability.asset] - Affected asset
 * @param {string} [props.entry.vulnerability.vuln_type] - Type of vulnerability
 * @param {string} [props.entry.vulnerability.description] - Detailed description
 * @param {string} [props.entry.vulnerability.impact] - Impact assessment
 * @param {string} [props.entry.vulnerability.steps_to_reproduce] - Reproduction steps
 * @param {number} [props.entry.vulnerability.cvss_score] - CVSS score
 * @param {string} [props.entry.timestamp] - When the vulnerability was found
 * @param {string} props.entry.vuln_hash - Unique hash identifier
 * @returns {JSX.Element} Expandable vulnerability card
 */
const VulnerabilityCard = ({ entry }) => {
  const [expanded, setExpanded] = useState(false);
  const vuln = entry.vulnerability;

  const severityColors = {
    critical: '#ef4444',
    high: '#f97316',
    medium: '#f59e0b',
    low: '#10b981',
    informational: '#6b7280'
  };

  const severity = (vuln.severity || 'medium').toLowerCase();
  const severityColor = severityColors[severity] || severityColors.medium;
  const timestamp = entry.timestamp
    ? new Date(entry.timestamp).toLocaleString()
    : 'Unknown';

  return (
    <div className="vulnerability-card">
      <div className="vuln-header" onClick={() => setExpanded(!expanded)}>
        <button className="expand-btn">
          {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
        </button>
        <AlertTriangle size={16} style={{ color: severityColor }} />
        <span className="vuln-title">{vuln.title || 'Untitled Vulnerability'}</span>
        <span className="severity-badge" style={{
          background: `${severityColor}20`,
          color: severityColor,
          borderColor: severityColor
        }}>
          {severity.toUpperCase()}
        </span>
      </div>

      {expanded && (
        <div className="vuln-details">
          <div className="detail-row">
            <span className="detail-label">Asset:</span>
            <span className="detail-value">{vuln.asset || 'N/A'}</span>
          </div>
          <div className="detail-row">
            <span className="detail-label">Type:</span>
            <span className="detail-value">{vuln.vuln_type || 'N/A'}</span>
          </div>
          {vuln.description && (
            <div className="description">
              <span className="detail-label">Description:</span>
              <p>{vuln.description}</p>
            </div>
          )}
          {vuln.impact && (
            <div className="description">
              <span className="detail-label">Impact:</span>
              <p>{vuln.impact}</p>
            </div>
          )}
          {vuln.steps_to_reproduce && (
            <div className="description">
              <span className="detail-label">Steps to Reproduce:</span>
              <pre>{vuln.steps_to_reproduce}</pre>
            </div>
          )}
          {vuln.cvss_score !== undefined && (
            <div className="detail-row">
              <span className="detail-label">CVSS Score:</span>
              <span className="detail-value">{vuln.cvss_score}</span>
            </div>
          )}
          <div className="detail-row meta">
            <span className="detail-label">Found:</span>
            <span className="detail-value">{timestamp}</span>
          </div>
          <div className="detail-row meta">
            <span className="detail-label">Hash:</span>
            <span className="detail-value mono">{entry.vuln_hash}</span>
          </div>
        </div>
      )}

      <style jsx>{`
        .vulnerability-card {
          background: rgba(239, 68, 68, 0.05);
          border: 1px solid rgba(239, 68, 68, 0.2);
          border-radius: var(--radius-sm);
          margin-bottom: 8px;
          overflow: hidden;
        }
        .vuln-header {
          display: flex;
          align-items: center;
          gap: 8px;
          padding: 12px;
          cursor: pointer;
          transition: background 0.2s;
        }
        .vuln-header:hover {
          background: rgba(255, 255, 255, 0.03);
        }
        .expand-btn {
          color: var(--text-muted);
          padding: 0;
        }
        .vuln-title {
          flex: 1;
          font-weight: 500;
          font-size: 0.9rem;
        }
        .severity-badge {
          font-size: 0.65rem;
          font-weight: 700;
          padding: 2px 8px;
          border-radius: 99px;
          border: 1px solid;
        }
        .vuln-details {
          padding: 0 12px 12px 38px;
          border-top: 1px solid rgba(255, 255, 255, 0.05);
        }
        .detail-row {
          display: flex;
          gap: 8px;
          margin-bottom: 6px;
          font-size: 0.85rem;
        }
        .detail-row.meta {
          font-size: 0.75rem;
          color: var(--text-muted);
        }
        .detail-label {
          color: var(--text-muted);
          min-width: 80px;
        }
        .detail-value {
          color: var(--text-secondary);
        }
        .detail-value.mono {
          font-family: monospace;
          font-size: 0.75rem;
        }
        .description {
          margin-bottom: 8px;
        }
        .description p {
          margin-top: 4px;
          font-size: 0.85rem;
          color: var(--text-secondary);
          line-height: 1.5;
        }
        .description pre {
          margin-top: 4px;
          font-size: 0.8rem;
          color: var(--text-secondary);
          background: rgba(0, 0, 0, 0.3);
          padding: 8px;
          border-radius: 4px;
          white-space: pre-wrap;
          overflow-x: auto;
        }
      `}</style>
    </div>
  );
};

/**
 * Main findings panel component that displays CTF flags and vulnerabilities in tabbed view.
 * Polls the API every 5 seconds for updates.
 * @param {Object} props - Component props
 * @param {string} props.sessionId - Session identifier for fetching findings
 * @returns {JSX.Element} Findings panel with tabs for CTF flags and vulnerabilities
 */
const FindingsPanel = ({ sessionId }) => {
  const [activeTab, setActiveTab] = useState('ctf');
  const [ctfSubmissions, setCtfSubmissions] = useState({});
  const [vulnerabilities, setVulnerabilities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const isMountedRef = useRef(true);

  const fetchFindings = useCallback(async () => {
    try {
      const [ctfData, vulnData] = await Promise.all([
        api.getCtfFindings(sessionId),
        api.getVulnerabilityFindings(sessionId)
      ]);
      if (isMountedRef.current) {
        setCtfSubmissions(ctfData.submissions || {});
        setVulnerabilities(vulnData.vulnerabilities || []);
        setError(null);
        setLoading(false);
      }
    } catch {
      if (isMountedRef.current) {
        setError('Failed to load findings');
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

  const ctfCount = Object.keys(ctfSubmissions).length;
  const vulnCount = vulnerabilities.length;
  const totalCount = ctfCount + vulnCount;

  if (loading) {
    return (
      <div className="findings-panel">
        <div className="section-header">
          <Shield size={18} />
          <h3>Findings</h3>
        </div>
        <SkeletonLoader variant="list" count={4} />
      </div>
    );
  }

  if (error) {
    return (
      <div className="findings-panel">
        <div className="section-header">
          <Shield size={18} />
          <h3>Findings</h3>
        </div>
        <div className="error-state">
          <p>{error}</p>
          <button onClick={fetchFindings} className="retry-btn">Retry</button>
        </div>
        <style jsx>{`
          .findings-panel {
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

  if (totalCount === 0) {
    return (
      <div className="findings-panel">
        <div className="section-header">
          <Shield size={18} />
          <h3>Findings</h3>
        </div>
        <div className="empty-state">No findings yet</div>
        <style jsx>{`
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
    <div className="findings-panel">
      <div className="section-header">
        <Shield size={18} />
        <h3>Findings</h3>
        <span className="count-badge">{totalCount}</span>
      </div>

      <div className="tabs">
        <button
          className={`tab ${activeTab === 'ctf' ? 'active' : ''}`}
          onClick={() => setActiveTab('ctf')}
        >
          <Flag size={14} />
          CTF Flags
          {ctfCount > 0 && <span className="tab-count">{ctfCount}</span>}
        </button>
        <button
          className={`tab ${activeTab === 'vulns' ? 'active' : ''}`}
          onClick={() => setActiveTab('vulns')}
        >
          <AlertTriangle size={14} />
          Vulnerabilities
          {vulnCount > 0 && <span className="tab-count">{vulnCount}</span>}
        </button>
      </div>

      <div className="findings-content card">
        {activeTab === 'ctf' && (
          <div className="ctf-list">
            {ctfCount === 0 ? (
              <div className="tab-empty">No CTF flags submitted</div>
            ) : (
              Object.entries(ctfSubmissions).map(([name, submission]) => (
                <CtfSubmission key={name} challengeName={name} submission={submission} />
              ))
            )}
          </div>
        )}

        {activeTab === 'vulns' && (
          <div className="vuln-list">
            {vulnCount === 0 ? (
              <div className="tab-empty">No vulnerabilities found</div>
            ) : (
              vulnerabilities.map((entry, idx) => (
                <VulnerabilityCard key={entry.vuln_hash || idx} entry={entry} />
              ))
            )}
          </div>
        )}
      </div>

      <style jsx>{`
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
        .tabs {
          display: flex;
          gap: 4px;
          margin-bottom: 12px;
        }
        .tab {
          display: flex;
          align-items: center;
          gap: 6px;
          padding: 8px 16px;
          font-size: 0.85rem;
          border-radius: var(--radius-sm);
          color: var(--text-muted);
          transition: all 0.2s;
        }
        .tab:hover {
          background: rgba(255, 255, 255, 0.05);
          color: var(--text-secondary);
        }
        .tab.active {
          background: var(--bg-tertiary);
          color: var(--text-primary);
        }
        .tab-count {
          background: rgba(255, 255, 255, 0.1);
          padding: 1px 6px;
          border-radius: 99px;
          font-size: 0.7rem;
        }
        .findings-content {
          max-height: 400px;
          overflow-y: auto;
        }
        .tab-empty {
          padding: 1.5rem;
          text-align: center;
          color: var(--text-muted);
          font-size: 0.85rem;
        }
      `}</style>
    </div>
  );
};

export default FindingsPanel;
