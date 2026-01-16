import React, { useState, useEffect, useMemo } from 'react';
import {
  Shield, AlertTriangle, CheckCircle2, XCircle, Filter, X,
  Search, ChevronDown, ChevronRight, Clock, TrendingUp,
  Activity, Target, BarChart3, FileText
} from 'lucide-react';
import * as api from '../api';
import ValidationRulesEditor from './ValidationRulesEditor';

const SEVERITY_LEVELS = ['critical', 'high', 'medium', 'low', 'informational'];
const SEVERITY_COLORS = {
  critical: '#ef4444',
  high: '#f97316',
  medium: '#f59e0b',
  low: '#10b981',
  informational: '#6b7280'
};

const CONFIDENCE_COLORS = {
  high: '#10b981',    // green: >80%
  medium: '#f59e0b',  // yellow: 50-80%
  low: '#ef4444'      // red: <50%
};

const TRIAGE_STATUS_OPTIONS = [
  { value: 'all', label: 'All Status' },
  { value: 'pending', label: 'Pending' },
  { value: 'approved', label: 'Approved' },
  { value: 'rejected', label: 'Rejected' }
];

const getConfidenceLevel = (score) => {
  if (score >= 0.8) return 'high';
  if (score >= 0.5) return 'medium';
  return 'low';
};

const getConfidenceLabel = (score) => {
  const level = getConfidenceLevel(score);
  return level.charAt(0).toUpperCase() + level.slice(1);
};

const TriageFindingCard = ({ entry, expanded, onToggle }) => {
  const vuln = entry.vulnerability;
  const severity = (vuln.severity || 'medium').toLowerCase();
  const severityColor = SEVERITY_COLORS[severity] || SEVERITY_COLORS.medium;
  const timestamp = entry.timestamp
    ? new Date(entry.timestamp).toLocaleString()
    : 'Unknown';

  const confidenceScore = entry.confidence_score ?? 0.5;
  const confidenceLevel = getConfidenceLevel(confidenceScore);
  const confidenceColor = CONFIDENCE_COLORS[confidenceLevel];

  const triageStatus = entry.triage_status || 'pending';
  const statusIcon = {
    approved: <CheckCircle2 size={14} className="status-icon-approved" />,
    rejected: <XCircle size={14} className="status-icon-rejected" />,
    pending: <Clock size={14} className="status-icon-pending" />
  }[triageStatus];

  return (
    <div
      className="triage-card"
      style={{ borderLeftColor: severityColor }}
    >
      <div className="card-header clickable" onClick={onToggle}>
        <div className="card-title-row">
          <button className="expand-btn">
            {expanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
          </button>
          <AlertTriangle size={18} style={{ color: severityColor }} />
          <span className="card-title">{vuln.title || 'Untitled Vulnerability'}</span>
          <span
            className="severity-badge"
            style={{
              background: `${severityColor}20`,
              color: severityColor,
              borderColor: severityColor
            }}
          >
            {severity.toUpperCase()}
          </span>
        </div>
        <div className="card-status">
          {statusIcon}
          <span className={`status-text status-${triageStatus}`}>
            {triageStatus.charAt(0).toUpperCase() + triageStatus.slice(1)}
          </span>
        </div>
      </div>

      {!expanded && (
        <div className="card-preview">
          <span className="preview-item">
            <span className="label">Asset:</span> {vuln.asset || 'N/A'}
          </span>
          <span className="preview-item">
            <span className="label">Type:</span> {vuln.vuln_type || 'N/A'}
          </span>
          {vuln.cvss_score !== undefined && (
            <span className="preview-item">
              <span className="label">CVSS:</span> {vuln.cvss_score}
            </span>
          )}
          <span className="preview-item">
            <span className="label">Confidence:</span>
            <span
              className="confidence-badge"
              style={{
                background: `${confidenceColor}20`,
                color: confidenceColor
              }}
            >
              {Math.round(confidenceScore * 100)}% ({getConfidenceLabel(confidenceScore)})
            </span>
          </span>
        </div>
      )}

      {expanded && (
        <div className="card-details">
          <div className="detail-section">
            <h4>Details</h4>
            <div className="detail-grid">
              <div className="detail-item">
                <span className="label">Asset:</span>
                <span>{vuln.asset || 'N/A'}</span>
              </div>
              <div className="detail-item">
                <span className="label">Type:</span>
                <span>{vuln.vuln_type || 'N/A'}</span>
              </div>
              {vuln.cvss_score !== undefined && (
                <div className="detail-item">
                  <span className="label">CVSS Score:</span>
                  <span>{vuln.cvss_score}</span>
                </div>
              )}
              <div className="detail-item">
                <span className="label">Confidence:</span>
                <span
                  className="confidence-badge"
                  style={{
                    background: `${confidenceColor}20`,
                    color: confidenceColor
                  }}
                >
                  {Math.round(confidenceScore * 100)}% ({getConfidenceLabel(confidenceScore)})
                </span>
              </div>
              <div className="detail-item">
                <span className="label">Discovered:</span>
                <span>{timestamp}</span>
              </div>
            </div>
          </div>

          {vuln.description && (
            <div className="detail-section">
              <h4>Description</h4>
              <p>{vuln.description}</p>
            </div>
          )}

          {vuln.impact && (
            <div className="detail-section">
              <h4>Impact</h4>
              <p>{vuln.impact}</p>
            </div>
          )}

          {vuln.steps_to_reproduce && (
            <div className="detail-section">
              <h4>Steps to Reproduce</h4>
              <pre className="steps-code">{vuln.steps_to_reproduce}</pre>
            </div>
          )}
        </div>
      )}

      <style jsx>{`
        .triage-card {
          background: var(--bg-secondary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-md);
          border-left-width: 3px;
          padding: 1rem;
          transition: all 0.2s ease;
          margin-bottom: 0.75rem;
        }
        .triage-card:hover {
          border-color: var(--accent-primary);
          box-shadow: 0 0 20px rgba(59, 130, 246, 0.1);
        }
        .card-header {
          display: flex;
          align-items: flex-start;
          justify-content: space-between;
          gap: 1rem;
        }
        .clickable {
          cursor: pointer;
        }
        .card-title-row {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          flex: 1;
          min-width: 0;
        }
        .expand-btn {
          color: var(--text-muted);
          padding: 0;
          background: none;
          border: none;
          cursor: pointer;
          display: flex;
          align-items: center;
          flex-shrink: 0;
        }
        .card-title {
          font-weight: 600;
          font-size: 1rem;
          color: var(--text-primary);
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
        .severity-badge {
          padding: 0.25rem 0.5rem;
          border-radius: var(--radius-sm);
          font-size: 0.7rem;
          font-weight: 600;
          border: 1px solid;
          white-space: nowrap;
          flex-shrink: 0;
        }
        .card-status {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          flex-shrink: 0;
        }
        .status-text {
          font-size: 0.85rem;
          font-weight: 500;
        }
        .status-approved {
          color: var(--success);
        }
        .status-rejected {
          color: var(--error);
        }
        .status-pending {
          color: var(--warning);
        }
        .status-icon-approved {
          color: var(--success);
        }
        .status-icon-rejected {
          color: var(--error);
        }
        .status-icon-pending {
          color: var(--warning);
        }
        .card-preview {
          display: flex;
          flex-wrap: wrap;
          gap: 1rem;
          margin-top: 0.75rem;
          padding-top: 0.75rem;
          border-top: 1px solid var(--border-color);
        }
        .preview-item {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          font-size: 0.85rem;
        }
        .label {
          color: var(--text-muted);
          font-weight: 500;
        }
        .confidence-badge {
          padding: 0.25rem 0.5rem;
          border-radius: var(--radius-sm);
          font-size: 0.75rem;
          font-weight: 600;
        }
        .card-details {
          margin-top: 0.75rem;
          padding-top: 0.75rem;
          border-top: 1px solid var(--border-color);
        }
        .detail-section {
          margin-bottom: 1rem;
        }
        .detail-section:last-child {
          margin-bottom: 0;
        }
        .detail-section h4 {
          font-size: 0.9rem;
          font-weight: 600;
          color: var(--text-primary);
          margin-bottom: 0.5rem;
        }
        .detail-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: 0.75rem;
        }
        .detail-item {
          display: flex;
          flex-direction: column;
          gap: 0.25rem;
        }
        .detail-item .label {
          font-size: 0.75rem;
        }
        .detail-section p {
          font-size: 0.9rem;
          color: var(--text-secondary);
          line-height: 1.5;
        }
        .steps-code {
          background: rgba(0, 0, 0, 0.4);
          padding: 0.75rem;
          border-radius: var(--radius-sm);
          font-family: 'JetBrains Mono', monospace;
          font-size: 0.85rem;
          overflow-x: auto;
          white-space: pre-wrap;
          word-break: break-word;
        }
      `}</style>
    </div>
  );
};

const TriageDashboard = ({ sessionId }) => {
  const [activeTab, setActiveTab] = useState('findings');
  const [findings, setFindings] = useState([]);
  const [triageStats, setTriageStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [searchQuery, setSearchQuery] = useState('');
  const [severityFilter, setSeverityFilter] = useState('all');
  const [confidenceFilter, setConfidenceFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [expandedCards, setExpandedCards] = useState(new Set());

  // Fetch findings and triage stats
  useEffect(() => {
    const fetchData = async () => {
      if (!sessionId) {
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        setError(null);

        const [findingsData, statsData] = await Promise.all([
          api.getVulnerabilityFindings(sessionId).catch(() => ({ findings: [] })),
          api.getTriageStats(sessionId).catch(() => null)
        ]);

        setFindings(findingsData.findings || []);
        setTriageStats(statsData);
      } catch (err) {
        console.error('Failed to fetch triage data:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [sessionId]);

  // Filter findings
  const filteredFindings = useMemo(() => {
    return findings.filter(entry => {
      const vuln = entry.vulnerability;

      // Severity filter
      if (severityFilter !== 'all') {
        const severity = (vuln.severity || 'medium').toLowerCase();
        if (severity !== severityFilter) return false;
      }

      // Confidence filter
      if (confidenceFilter !== 'all') {
        const confidence = entry.confidence_score ?? 0.5;
        const level = getConfidenceLevel(confidence);
        if (level !== confidenceFilter) return false;
      }

      // Status filter
      if (statusFilter !== 'all') {
        const status = entry.triage_status || 'pending';
        if (status !== statusFilter) return false;
      }

      // Search filter
      if (searchQuery.trim()) {
        const query = searchQuery.toLowerCase();
        const searchableFields = [
          vuln.title,
          vuln.vuln_type,
          vuln.asset,
          vuln.description
        ].filter(Boolean);

        return searchableFields.some(field =>
          field.toLowerCase().includes(query)
        );
      }

      return true;
    });
  }, [findings, searchQuery, severityFilter, confidenceFilter, statusFilter]);

  const toggleCard = (index) => {
    setExpandedCards(prev => {
      const next = new Set(prev);
      if (next.has(index)) {
        next.delete(index);
      } else {
        next.add(index);
      }
      return next;
    });
  };

  const clearFilters = () => {
    setSearchQuery('');
    setSeverityFilter('all');
    setConfidenceFilter('all');
    setStatusFilter('all');
  };

  const hasActiveFilters = searchQuery.trim() ||
    severityFilter !== 'all' ||
    confidenceFilter !== 'all' ||
    statusFilter !== 'all';

  if (loading) {
    return (
      <div className="triage-dashboard">
        <div className="loading-state">
          <Activity size={24} className="spin" />
          <span>Loading triage data...</span>
        </div>
        <style jsx>{`
          .triage-dashboard {
            width: 100%;
            height: 100%;
          }
          .loading-state {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 1rem;
            padding: 3rem;
            color: var(--text-muted);
          }
          @keyframes spin {
            from { transform: rotate(0deg); }
            to { transform: rotate(360deg); }
          }
          .spin {
            animation: spin 1s linear infinite;
          }
        `}</style>
      </div>
    );
  }

  if (error) {
    return (
      <div className="triage-dashboard">
        <div className="error-state">
          <AlertTriangle size={24} className="error-icon" />
          <span>Failed to load triage data: {error}</span>
        </div>
        <style jsx>{`
          .triage-dashboard {
            width: 100%;
            height: 100%;
          }
          .error-state {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 1rem;
            padding: 3rem;
          }
          .error-icon {
            color: var(--error);
          }
        `}</style>
      </div>
    );
  }

  return (
    <div className="triage-dashboard">
      {/* Tabs */}
      <div className="triage-tabs">
        <button
          className={`triage-tab ${activeTab === 'findings' ? 'active' : ''}`}
          onClick={() => setActiveTab('findings')}
        >
          <Shield size={18} />
          <span>Findings</span>
        </button>
        <button
          className={`triage-tab ${activeTab === 'rules' ? 'active' : ''}`}
          onClick={() => setActiveTab('rules')}
        >
          <FileText size={18} />
          <span>Validation Rules</span>
        </button>
      </div>

      {/* Tab Content */}
      {activeTab === 'rules' ? (
        <ValidationRulesEditor />
      ) : (
        <div className="findings-content">
          {/* Stats Grid */}
          {triageStats && (
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon total">
              <Target size={24} />
            </div>
            <div className="stat-info">
              <span className="stat-label">Total Triages</span>
              <span className="stat-value">{triageStats.total_triages || 0}</span>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon valid">
              <CheckCircle2 size={24} />
            </div>
            <div className="stat-info">
              <span className="stat-label">Valid Findings</span>
              <span className="stat-value">{triageStats.phase_3_completions || 0}</span>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon rejected">
              <XCircle size={24} />
            </div>
            <div className="stat-info">
              <span className="stat-label">False Positives</span>
              <span className="stat-value">{triageStats.false_positive_count || 0}</span>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon rate">
              <TrendingUp size={24} />
            </div>
            <div className="stat-info">
              <span className="stat-label">FP Rate</span>
              <span className="stat-value">
                {triageStats.false_positive_rate
                  ? `${(triageStats.false_positive_rate * 100).toFixed(1)}%`
                  : '0.0%'
                }
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="filters-section">
        <div className="filter-bar">
          <div className="search-input-wrapper">
            <Search size={16} className="search-icon" />
            <input
              type="text"
              className="search-input"
              placeholder="Search findings..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          <select
            className="filter-select"
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
          >
            <option value="all">All Severities</option>
            {SEVERITY_LEVELS.map(level => (
              <option key={level} value={level}>
                {level.charAt(0).toUpperCase() + level.slice(1)}
              </option>
            ))}
          </select>

          <select
            className="filter-select"
            value={confidenceFilter}
            onChange={(e) => setConfidenceFilter(e.target.value)}
          >
            <option value="all">All Confidence</option>
            <option value="high">High (&gt;80%)</option>
            <option value="medium">Medium (50-80%)</option>
            <option value="low">Low (&lt;50%)</option>
          </select>

          <select
            className="filter-select"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            {TRIAGE_STATUS_OPTIONS.map(opt => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>

          {hasActiveFilters && (
            <button className="btn-clear" onClick={clearFilters} title="Clear filters">
              <X size={16} />
              <span>Clear</span>
            </button>
          )}
        </div>

        <div className="result-count">
          {filteredFindings.length} of {findings.length} finding{findings.length !== 1 ? 's' : ''}
        </div>
      </div>

      {/* Findings List */}
      <div className="findings-list">
        {filteredFindings.length === 0 ? (
          <div className="empty-state">
            <Shield size={48} className="empty-icon" />
            <h3>No findings to display</h3>
            <p>
              {findings.length === 0
                ? 'No vulnerabilities have been triaged yet.'
                : 'No findings match your current filters.'}
            </p>
            {hasActiveFilters && (
              <button className="btn-secondary" onClick={clearFilters}>
                Clear Filters
              </button>
            )}
          </div>
        ) : (
          filteredFindings.map((entry, index) => (
            <TriageFindingCard
              key={entry.vuln_hash || index}
              entry={entry}
              expanded={expandedCards.has(index)}
              onToggle={() => toggleCard(index)}
            />
          ))
        )}
      </div>
        </div>
      )}

      <style jsx>{`
        .triage-dashboard {
          width: 100%;
          display: flex;
          flex-direction: column;
          gap: 1.5rem;
        }

        .triage-tabs {
          display: flex;
          gap: 0.5rem;
          border-bottom: 1px solid var(--border-color);
          padding-bottom: 0.5rem;
          margin-bottom: 1rem;
        }

        .triage-tab {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.5rem 1rem;
          background: transparent;
          border: none;
          border-bottom: 2px solid transparent;
          color: var(--text-muted);
          font-size: 0.9rem;
          font-weight: 500;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .triage-tab:hover {
          color: var(--text-primary);
          background: rgba(255, 255, 255, 0.03);
        }

        .triage-tab.active {
          color: var(--accent-primary);
          border-bottom-color: var(--accent-primary);
        }

        .findings-content {
          display: flex;
          flex-direction: column;
          gap: 1.5rem;
        }

        .stats-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
          gap: 1rem;
        }

        .stat-card {
          background: var(--bg-secondary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-md);
          padding: 1rem;
          display: flex;
          align-items: center;
          gap: 1rem;
          transition: all 0.2s ease;
        }

        .stat-card:hover {
          border-color: var(--accent-primary);
          box-shadow: 0 0 20px rgba(59, 130, 246, 0.1);
        }

        .stat-icon {
          width: 48px;
          height: 48px;
          border-radius: var(--radius-md);
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
        }

        .stat-icon.total {
          background: rgba(59, 130, 246, 0.15);
          color: var(--accent-primary);
        }

        .stat-icon.valid {
          background: rgba(16, 185, 129, 0.15);
          color: var(--success);
        }

        .stat-icon.rejected {
          background: rgba(239, 68, 68, 0.15);
          color: var(--error);
        }

        .stat-icon.rate {
          background: rgba(245, 158, 11, 0.15);
          color: var(--warning);
        }

        .stat-info {
          display: flex;
          flex-direction: column;
          gap: 0.25rem;
        }

        .stat-label {
          font-size: 0.85rem;
          color: var(--text-muted);
          font-weight: 500;
        }

        .stat-value {
          font-size: 1.5rem;
          font-weight: 700;
          color: var(--text-primary);
        }

        .filters-section {
          display: flex;
          flex-direction: column;
          gap: 0.75rem;
        }

        .filter-bar {
          display: flex;
          gap: 0.75rem;
          flex-wrap: wrap;
          align-items: center;
        }

        .search-input-wrapper {
          position: relative;
          flex: 1;
          min-width: 200px;
        }

        .search-icon {
          position: absolute;
          left: 0.75rem;
          top: 50%;
          transform: translateY(-50%);
          color: var(--text-muted);
          pointer-events: none;
        }

        .search-input {
          width: 100%;
          padding: 0.5rem 0.75rem 0.5rem 2.5rem;
          background: var(--bg-secondary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-sm);
          color: var(--text-primary);
          font-size: 0.9rem;
          transition: all 0.2s ease;
        }

        .search-input:focus {
          outline: none;
          border-color: var(--accent-primary);
          box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
        }

        .filter-select {
          padding: 0.5rem 0.75rem;
          background: var(--bg-secondary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-sm);
          color: var(--text-primary);
          font-size: 0.9rem;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .filter-select:hover {
          border-color: var(--accent-primary);
        }

        .filter-select:focus {
          outline: none;
          border-color: var(--accent-primary);
          box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
        }

        .btn-clear {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.5rem 0.75rem;
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-sm);
          color: var(--text-secondary);
          font-size: 0.9rem;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .btn-clear:hover {
          background: rgba(239, 68, 68, 0.15);
          border-color: var(--error);
          color: var(--error);
        }

        .btn-secondary {
          padding: 0.5rem 1rem;
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-sm);
          color: var(--text-primary);
          font-size: 0.9rem;
          cursor: pointer;
          transition: all 0.2s ease;
        }

        .btn-secondary:hover {
          background: rgba(255, 255, 255, 0.1);
        }

        .result-count {
          font-size: 0.85rem;
          color: var(--text-muted);
        }

        .findings-list {
          display: flex;
          flex-direction: column;
        }

        .empty-state {
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          gap: 1rem;
          padding: 3rem;
          text-align: center;
        }

        .empty-icon {
          color: var(--text-muted);
          opacity: 0.5;
        }

        .empty-state h3 {
          font-size: 1.1rem;
          font-weight: 600;
          color: var(--text-primary);
        }

        .empty-state p {
          font-size: 0.9rem;
          color: var(--text-muted);
          max-width: 400px;
        }

        @media (max-width: 768px) {
          .stats-grid {
            grid-template-columns: 1fr;
          }

          .filter-bar {
            flex-direction: column;
            align-items: stretch;
          }

          .search-input-wrapper {
            min-width: 100%;
          }

          .filter-select {
            width: 100%;
          }
        }
      `}</style>
    </div>
  );
};

export default TriageDashboard;
