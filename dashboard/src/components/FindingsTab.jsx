import React, { useState, useEffect, useCallback, useRef, useMemo } from 'react';
import {
  Flag, Shield, AlertTriangle, ChevronDown, ChevronRight, Clock,
  Search, Filter, X, Copy, Check, ChevronsDown, ChevronsUp,
  ArrowUpDown, Download
} from 'lucide-react';
import * as api from '../api';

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

const getConfidenceLevel = (score) => {
  if (score >= 0.8) return 'high';
  if (score >= 0.5) return 'medium';
  return 'low';
};

const getConfidenceLabel = (score) => {
  const level = getConfidenceLevel(score);
  return level.charAt(0).toUpperCase() + level.slice(1);
};

// CVSS metric labels for tooltip
const CVSS_METRIC_LABELS = {
  AV: { label: 'Attack Vector', values: { N: 'Network', A: 'Adjacent', L: 'Local', P: 'Physical' } },
  AC: { label: 'Attack Complexity', values: { L: 'Low', H: 'High' } },
  PR: { label: 'Privileges Required', values: { N: 'None', L: 'Low', H: 'High' } },
  UI: { label: 'User Interaction', values: { N: 'None', R: 'Required' } },
  S: { label: 'Scope', values: { U: 'Unchanged', C: 'Changed' } },
  C: { label: 'Confidentiality', values: { N: 'None', L: 'Low', H: 'High' } },
  I: { label: 'Integrity', values: { N: 'None', L: 'Low', H: 'High' } },
  A: { label: 'Availability', values: { N: 'None', L: 'Low', H: 'High' } }
};

const parseCvssVector = (vector) => {
  if (!vector || !vector.startsWith('CVSS:3.1/')) return null;

  const metrics = {};
  const parts = vector.split('/').slice(1); // Skip "CVSS:3.1"

  parts.forEach(part => {
    const [key, value] = part.split(':');
    metrics[key] = value;
  });

  return metrics;
};

const CvssDisplay = ({ score, vector }) => {
  const [showTooltip, setShowTooltip] = useState(false);
  const metrics = parseCvssVector(vector);

  if (score === undefined && !vector) return null;

  return (
    <div
      className="cvss-display"
      onMouseEnter={() => setShowTooltip(true)}
      onMouseLeave={() => setShowTooltip(false)}
    >
      <div className="cvss-score">
        <span className="cvss-value">{score ?? 'N/A'}</span>
        {vector && <span className="cvss-version">v3.1</span>}
      </div>

      {showTooltip && metrics && (
        <div className="cvss-tooltip">
          <div className="tooltip-header">
            <strong>CVSS v3.1 Breakdown</strong>
            <div className="tooltip-vector">{vector}</div>
          </div>
          <div className="tooltip-metrics">
            {Object.entries(CVSS_METRIC_LABELS).map(([key, { label, values }]) => {
              const value = metrics[key];
              if (!value) return null;
              return (
                <div key={key} className="metric-row">
                  <span className="metric-label">{label}:</span>
                  <span className="metric-value">
                    {values[value] || value} ({value})
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      <style jsx>{`
        .cvss-display {
          position: relative;
          display: inline-block;
        }
        .cvss-score {
          display: flex;
          align-items: center;
          gap: 0.25rem;
        }
        .cvss-value {
          font-weight: 700;
          font-family: monospace;
          font-size: 0.9rem;
        }
        .cvss-version {
          font-size: 0.65rem;
          color: var(--text-muted);
          font-weight: 500;
        }
        .cvss-tooltip {
          position: absolute;
          top: 100%;
          left: 0;
          margin-top: 0.5rem;
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-md);
          padding: 0.75rem;
          min-width: 300px;
          max-width: 400px;
          box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
          z-index: 1000;
          font-size: 0.85rem;
        }
        .tooltip-header {
          margin-bottom: 0.75rem;
          padding-bottom: 0.5rem;
          border-bottom: 1px solid var(--border-color);
        }
        .tooltip-header strong {
          display: block;
          color: var(--text-primary);
          margin-bottom: 0.25rem;
        }
        .tooltip-vector {
          font-family: monospace;
          font-size: 0.7rem;
          color: var(--text-muted);
          word-break: break-all;
        }
        .tooltip-metrics {
          display: flex;
          flex-direction: column;
          gap: 0.5rem;
        }
        .metric-row {
          display: flex;
          justify-content: space-between;
          gap: 1rem;
        }
        .metric-label {
          color: var(--text-muted);
          font-weight: 500;
          min-width: 140px;
        }
        .metric-value {
          color: var(--text-primary);
          font-weight: 600;
          text-align: right;
        }
      `}</style>
    </div>
  );
};

const CtfFindingCard = ({ challengeName, submission, onCopy }) => {
  const [copied, setCopied] = useState(false);
  const submittedAt = submission.submitted_at
    ? new Date(submission.submitted_at).toLocaleString()
    : 'Unknown';

  const handleCopy = async () => {
    const text = `Challenge: ${challengeName}\nFlag: ${submission.flag}\nSubmitted: ${submittedAt}`;
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
    onCopy?.();
  };

  return (
    <div className="finding-card ctf-card">
      <div className="card-header">
        <div className="card-title-row">
          <Flag size={18} className="icon-success" />
          <span className="card-title">{challengeName}</span>
        </div>
        <button
          className="btn-icon copy-btn"
          onClick={handleCopy}
          title="Copy details"
        >
          {copied ? <Check size={14} className="icon-success" /> : <Copy size={14} />}
        </button>
      </div>
      <div className="flag-display">
        <code>{submission.flag}</code>
      </div>
      <div className="card-meta">
        <Clock size={12} />
        <span>{submittedAt}</span>
      </div>
      <style jsx>{`
        .finding-card {
          background: var(--bg-secondary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-md);
          padding: 1rem;
          transition: all 0.2s ease;
        }
        .finding-card:hover {
          border-color: var(--accent-primary);
          box-shadow: 0 0 20px rgba(59, 130, 246, 0.1);
        }
        .ctf-card {
          border-left: 3px solid var(--success);
        }
        .card-header {
          display: flex;
          align-items: flex-start;
          justify-content: space-between;
          gap: 1rem;
          margin-bottom: 0.75rem;
        }
        .card-title-row {
          display: flex;
          align-items: center;
          gap: 0.5rem;
        }
        .card-title {
          font-weight: 600;
          font-size: 1rem;
          color: var(--text-primary);
        }
        .icon-success { color: var(--success); }
        .copy-btn {
          color: var(--text-muted);
          opacity: 0.5;
          transition: opacity 0.2s;
        }
        .finding-card:hover .copy-btn {
          opacity: 1;
        }
        .flag-display {
          background: rgba(0, 0, 0, 0.4);
          padding: 0.75rem 1rem;
          border-radius: var(--radius-sm);
          margin-bottom: 0.75rem;
          overflow-x: auto;
        }
        .flag-display code {
          font-family: 'JetBrains Mono', 'Fira Code', monospace;
          font-size: 0.9rem;
          color: var(--success);
          word-break: break-all;
        }
        .card-meta {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          font-size: 0.75rem;
          color: var(--text-muted);
        }
      `}</style>
    </div>
  );
};

const VulnerabilityFindingCard = ({ entry, expanded, onToggle, onCopy }) => {
  const [copied, setCopied] = useState(false);
  const vuln = entry.vulnerability;
  const severity = (vuln.severity || 'medium').toLowerCase();
  const severityColor = SEVERITY_COLORS[severity] || SEVERITY_COLORS.medium;
  const timestamp = entry.timestamp
    ? new Date(entry.timestamp).toLocaleString()
    : 'Unknown';

  const confidenceScore = entry.confidence_score ?? vuln.confidence_score ?? null;
  const confidenceLevel = confidenceScore !== null ? getConfidenceLevel(confidenceScore) : null;
  const confidenceColor = confidenceLevel ? CONFIDENCE_COLORS[confidenceLevel] : null;

  const handleCopy = async (e) => {
    e.stopPropagation();
    const confidenceText = confidenceScore !== null
      ? `Confidence: ${Math.round(confidenceScore * 100)}% (${getConfidenceLabel(confidenceScore)})`
      : '';
    const cvssText = vuln.cvss_score !== undefined
      ? `CVSS Score: ${vuln.cvss_score}${vuln.cvss_vector ? `\nCVSS Vector: ${vuln.cvss_vector}` : ''}`
      : '';
    const text = `Title: ${vuln.title || 'Untitled'}
Severity: ${severity.toUpperCase()}
Asset: ${vuln.asset || 'N/A'}
Type: ${vuln.vuln_type || 'N/A'}${cvssText ? `\n${cvssText}` : ''}${confidenceText ? `\n${confidenceText}` : ''}

Description:
${vuln.description || 'N/A'}

Impact:
${vuln.impact || 'N/A'}

Steps to Reproduce:
${vuln.steps_to_reproduce || 'N/A'}

Hash: ${entry.vuln_hash}
Found: ${timestamp}`;

    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
    onCopy?.();
  };

  return (
    <div
      className="finding-card vuln-card"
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
          {confidenceScore !== null && (
            <span
              className="confidence-badge"
              style={{
                background: `${confidenceColor}20`,
                color: confidenceColor
              }}
            >
              {Math.round(confidenceScore * 100)}%
            </span>
          )}
        </div>
        <button
          className="btn-icon copy-btn"
          onClick={handleCopy}
          title="Copy details"
        >
          {copied ? <Check size={14} className="icon-success" /> : <Copy size={14} />}
        </button>
      </div>

      {!expanded && (
        <div className="card-preview">
          <span className="preview-item">
            <span className="label">Asset:</span> {vuln.asset || 'N/A'}
          </span>
          <span className="preview-item">
            <span className="label">Type:</span> {vuln.vuln_type || 'N/A'}
          </span>
          {(vuln.cvss_score !== undefined || vuln.cvss_vector) && (
            <span className="preview-item">
              <span className="label">CVSS:</span>
              <CvssDisplay score={vuln.cvss_score} vector={vuln.cvss_vector} />
            </span>
          )}
          {confidenceScore !== null && (
            <span className="preview-item">
              <span className="label">Confidence:</span>
              <span
                className="confidence-badge-inline"
                style={{ color: confidenceColor }}
              >
                {Math.round(confidenceScore * 100)}% ({getConfidenceLabel(confidenceScore)})
              </span>
            </span>
          )}
        </div>
      )}

      {expanded && (
        <div className="card-details">
          <div className="details-grid">
            <div className="detail-item">
              <span className="detail-label">Asset</span>
              <span className="detail-value">{vuln.asset || 'N/A'}</span>
            </div>
            <div className="detail-item">
              <span className="detail-label">Type</span>
              <span className="detail-value">{vuln.vuln_type || 'N/A'}</span>
            </div>
            {(vuln.cvss_score !== undefined || vuln.cvss_vector) && (
              <div className="detail-item">
                <span className="detail-label">CVSS Score</span>
                <span className="detail-value cvss">
                  <CvssDisplay score={vuln.cvss_score} vector={vuln.cvss_vector} />
                </span>
              </div>
            )}
            {confidenceScore !== null && (
              <div className="detail-item">
                <span className="detail-label">Confidence</span>
                <span
                  className="detail-value confidence-badge-inline"
                  style={{ color: confidenceColor }}
                >
                  {Math.round(confidenceScore * 100)}% ({getConfidenceLabel(confidenceScore)})
                </span>
              </div>
            )}
          </div>

          {vuln.description && (
            <div className="detail-section">
              <span className="detail-label">Description</span>
              <p className="detail-text">{vuln.description}</p>
            </div>
          )}

          {vuln.impact && (
            <div className="detail-section">
              <span className="detail-label">Impact</span>
              <p className="detail-text">{vuln.impact}</p>
            </div>
          )}

          {vuln.steps_to_reproduce && (
            <div className="detail-section">
              <span className="detail-label">Steps to Reproduce</span>
              <pre className="detail-pre">{vuln.steps_to_reproduce}</pre>
            </div>
          )}

          <div className="card-footer">
            <div className="meta-item">
              <Clock size={12} />
              <span>Found: {timestamp}</span>
            </div>
            <div className="meta-item">
              <span className="hash">Hash: {entry.vuln_hash}</span>
            </div>
          </div>
        </div>
      )}

      <style jsx>{`
        .finding-card {
          background: var(--bg-secondary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-md);
          padding: 1rem;
          transition: all 0.2s ease;
        }
        .finding-card:hover {
          border-color: var(--accent-primary);
          box-shadow: 0 0 20px rgba(59, 130, 246, 0.1);
        }
        .vuln-card {
          border-left: 3px solid;
        }
        .card-header {
          display: flex;
          align-items: flex-start;
          justify-content: space-between;
          gap: 1rem;
        }
        .card-header.clickable {
          cursor: pointer;
        }
        .card-title-row {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          flex-wrap: wrap;
        }
        .expand-btn {
          color: var(--text-muted);
          padding: 0;
        }
        .card-title {
          font-weight: 600;
          font-size: 1rem;
          color: var(--text-primary);
        }
        .severity-badge {
          font-size: 0.65rem;
          font-weight: 700;
          padding: 2px 8px;
          border-radius: 99px;
          border: 1px solid;
          white-space: nowrap;
        }
        .confidence-badge {
          font-size: 0.65rem;
          font-weight: 700;
          padding: 2px 8px;
          border-radius: 99px;
          white-space: nowrap;
        }
        .confidence-badge-inline {
          font-weight: 600;
          font-size: 0.85rem;
        }
        .icon-success { color: var(--success); }
        .copy-btn {
          color: var(--text-muted);
          opacity: 0.5;
          transition: opacity 0.2s;
          flex-shrink: 0;
        }
        .finding-card:hover .copy-btn {
          opacity: 1;
        }
        .card-preview {
          display: flex;
          gap: 1.5rem;
          margin-top: 0.75rem;
          font-size: 0.85rem;
          color: var(--text-secondary);
          flex-wrap: wrap;
        }
        .preview-item .label {
          color: var(--text-muted);
          margin-right: 0.25rem;
        }
        .card-details {
          margin-top: 1rem;
          padding-top: 1rem;
          border-top: 1px solid var(--border-color);
        }
        .details-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
          gap: 1rem;
          margin-bottom: 1rem;
        }
        .detail-item {
          display: flex;
          flex-direction: column;
          gap: 0.25rem;
        }
        .detail-label {
          font-size: 0.75rem;
          font-weight: 600;
          text-transform: uppercase;
          color: var(--text-muted);
          letter-spacing: 0.05em;
        }
        .detail-value {
          font-size: 0.9rem;
          color: var(--text-primary);
        }
        .detail-value.cvss {
          font-weight: 700;
          font-family: monospace;
        }
        .detail-section {
          margin-bottom: 1rem;
        }
        .detail-text {
          margin-top: 0.5rem;
          font-size: 0.9rem;
          color: var(--text-secondary);
          line-height: 1.6;
        }
        .detail-pre {
          margin-top: 0.5rem;
          font-size: 0.85rem;
          color: var(--text-secondary);
          background: rgba(0, 0, 0, 0.3);
          padding: 1rem;
          border-radius: var(--radius-sm);
          white-space: pre-wrap;
          overflow-x: auto;
          line-height: 1.5;
        }
        .card-footer {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-top: 1rem;
          padding-top: 0.75rem;
          border-top: 1px solid var(--border-color);
          flex-wrap: wrap;
          gap: 0.5rem;
        }
        .meta-item {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          font-size: 0.75rem;
          color: var(--text-muted);
        }
        .hash {
          font-family: monospace;
        }
      `}</style>
    </div>
  );
};

const FilterBar = ({
  searchTerm,
  onSearchChange,
  selectedSeverities,
  onSeverityChange,
  selectedTypes,
  onTypeChange,
  availableTypes,
  sortBy,
  onSortChange,
  findingType
}) => {
  const [showFilters, setShowFilters] = useState(false);

  const toggleSeverity = (sev) => {
    if (selectedSeverities.includes(sev)) {
      onSeverityChange(selectedSeverities.filter(s => s !== sev));
    } else {
      onSeverityChange([...selectedSeverities, sev]);
    }
  };

  const toggleType = (type) => {
    if (selectedTypes.includes(type)) {
      onTypeChange(selectedTypes.filter(t => t !== type));
    } else {
      onTypeChange([...selectedTypes, type]);
    }
  };

  const clearFilters = () => {
    onSearchChange('');
    onSeverityChange([]);
    onTypeChange([]);
    onSortChange('date-desc');
  };

  const hasFilters = searchTerm || selectedSeverities.length > 0 || selectedTypes.length > 0;

  return (
    <div className="filter-bar">
      <div className="filter-row">
        <div className="search-box">
          <Search size={16} className="search-icon" />
          <input
            type="text"
            placeholder={findingType === 'ctf' ? 'Search challenges...' : 'Search vulnerabilities...'}
            value={searchTerm}
            onChange={(e) => onSearchChange(e.target.value)}
          />
          {searchTerm && (
            <button className="clear-btn" onClick={() => onSearchChange('')}>
              <X size={14} />
            </button>
          )}
        </div>

        {findingType === 'vulns' && (
          <>
            <button
              className={`filter-toggle ${showFilters ? 'active' : ''}`}
              onClick={() => setShowFilters(!showFilters)}
            >
              <Filter size={14} />
              <span>Filters</span>
              {hasFilters && <span className="filter-count">{selectedSeverities.length + selectedTypes.length}</span>}
            </button>

            <div className="sort-select">
              <ArrowUpDown size={14} />
              <select value={sortBy} onChange={(e) => onSortChange(e.target.value)}>
                <option value="date-desc">Newest First</option>
                <option value="date-asc">Oldest First</option>
                <option value="severity-desc">Severity (High to Low)</option>
                <option value="severity-asc">Severity (Low to High)</option>
                <option value="title-asc">Title (A-Z)</option>
                <option value="title-desc">Title (Z-A)</option>
              </select>
            </div>
          </>
        )}

        {hasFilters && (
          <button className="clear-all-btn" onClick={clearFilters}>
            <X size={14} />
            Clear All
          </button>
        )}
      </div>

      {showFilters && findingType === 'vulns' && (
        <div className="filter-panel">
          <div className="filter-group">
            <label>Severity</label>
            <div className="filter-chips">
              {SEVERITY_LEVELS.map(sev => (
                <button
                  key={sev}
                  className={`chip ${selectedSeverities.includes(sev) ? 'active' : ''}`}
                  onClick={() => toggleSeverity(sev)}
                  style={{
                    '--chip-color': SEVERITY_COLORS[sev]
                  }}
                >
                  {sev}
                </button>
              ))}
            </div>
          </div>

          {availableTypes.length > 0 && (
            <div className="filter-group">
              <label>Vulnerability Type</label>
              <div className="filter-chips">
                {availableTypes.map(type => (
                  <button
                    key={type}
                    className={`chip type-chip ${selectedTypes.includes(type) ? 'active' : ''}`}
                    onClick={() => toggleType(type)}
                  >
                    {type}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      <style jsx>{`
        .filter-bar {
          margin-bottom: 1.5rem;
        }
        .filter-row {
          display: flex;
          gap: 0.75rem;
          align-items: center;
          flex-wrap: wrap;
        }
        .search-box {
          flex: 1;
          min-width: 200px;
          max-width: 400px;
          position: relative;
          display: flex;
          align-items: center;
        }
        .search-icon {
          position: absolute;
          left: 12px;
          color: var(--text-muted);
        }
        .search-box input {
          width: 100%;
          padding: 0.625rem 2.5rem 0.625rem 2.5rem;
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-sm);
          color: var(--text-primary);
          font-size: 0.9rem;
          transition: border-color 0.2s;
        }
        .search-box input:focus {
          outline: none;
          border-color: var(--accent-primary);
        }
        .search-box input::placeholder {
          color: var(--text-muted);
        }
        .clear-btn {
          position: absolute;
          right: 8px;
          padding: 4px;
          color: var(--text-muted);
          border-radius: 4px;
        }
        .clear-btn:hover {
          color: var(--text-primary);
          background: rgba(255, 255, 255, 0.1);
        }
        .filter-toggle {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.625rem 1rem;
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-sm);
          color: var(--text-secondary);
          font-size: 0.9rem;
          cursor: pointer;
          transition: all 0.2s;
        }
        .filter-toggle:hover, .filter-toggle.active {
          border-color: var(--accent-primary);
          color: var(--text-primary);
        }
        .filter-count {
          background: var(--accent-primary);
          color: white;
          font-size: 0.7rem;
          font-weight: 700;
          padding: 2px 6px;
          border-radius: 99px;
        }
        .sort-select {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0 0.5rem 0 0.75rem;
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-sm);
          color: var(--text-secondary);
        }
        .sort-select select {
          padding: 0.625rem 0.5rem;
          background: transparent;
          border: none;
          color: var(--text-primary);
          font-size: 0.9rem;
          cursor: pointer;
        }
        .sort-select select:focus {
          outline: none;
        }
        .clear-all-btn {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.625rem 1rem;
          background: rgba(239, 68, 68, 0.1);
          border: 1px solid rgba(239, 68, 68, 0.3);
          border-radius: var(--radius-sm);
          color: var(--error);
          font-size: 0.85rem;
          cursor: pointer;
          transition: all 0.2s;
        }
        .clear-all-btn:hover {
          background: rgba(239, 68, 68, 0.2);
        }
        .filter-panel {
          margin-top: 1rem;
          padding: 1rem;
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-md);
        }
        .filter-group {
          margin-bottom: 1rem;
        }
        .filter-group:last-child {
          margin-bottom: 0;
        }
        .filter-group label {
          display: block;
          font-size: 0.75rem;
          font-weight: 600;
          text-transform: uppercase;
          color: var(--text-muted);
          margin-bottom: 0.5rem;
          letter-spacing: 0.05em;
        }
        .filter-chips {
          display: flex;
          flex-wrap: wrap;
          gap: 0.5rem;
        }
        .chip {
          padding: 0.375rem 0.75rem;
          background: rgba(255, 255, 255, 0.05);
          border: 1px solid var(--border-color);
          border-radius: 99px;
          color: var(--text-secondary);
          font-size: 0.8rem;
          cursor: pointer;
          transition: all 0.2s;
          text-transform: capitalize;
        }
        .chip:hover {
          border-color: var(--chip-color, var(--accent-primary));
          color: var(--chip-color, var(--accent-primary));
        }
        .chip.active {
          background: var(--chip-color, var(--accent-primary));
          border-color: var(--chip-color, var(--accent-primary));
          color: white;
        }
        .chip.type-chip {
          --chip-color: var(--accent-primary);
        }
      `}</style>
    </div>
  );
};

const FindingsTab = ({ sessionId }) => {
  const [activeTab, setActiveTab] = useState('vulns');
  const [ctfSubmissions, setCtfSubmissions] = useState({});
  const [vulnerabilities, setVulnerabilities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const isMountedRef = useRef(true);

  // Filter states
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedSeverities, setSelectedSeverities] = useState([]);
  const [selectedTypes, setSelectedTypes] = useState([]);
  const [sortBy, setSortBy] = useState('date-desc');

  // Expansion states
  const [expandedCards, setExpandedCards] = useState(new Set());
  const [allExpanded, setAllExpanded] = useState(false);

  const fetchFindings = useCallback(async () => {
    try {
      setError(null);
      const [ctfData, vulnData] = await Promise.all([
        api.getCtfFindings(sessionId),
        api.getVulnerabilityFindings(sessionId)
      ]);
      if (isMountedRef.current) {
        setCtfSubmissions(ctfData.submissions || {});
        setVulnerabilities(vulnData.vulnerabilities || []);
        setLoading(false);
      }
    } catch (err) {
      if (isMountedRef.current) {
        console.error("Failed to fetch findings", err);
        setError("Failed to load findings");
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

  // Get unique vulnerability types
  const availableTypes = useMemo(() => {
    const types = new Set();
    vulnerabilities.forEach(v => {
      if (v.vulnerability?.vuln_type) {
        types.add(v.vulnerability.vuln_type);
      }
    });
    return Array.from(types).sort();
  }, [vulnerabilities]);

  // Filter and sort vulnerabilities
  const filteredVulnerabilities = useMemo(() => {
    let filtered = [...vulnerabilities];

    // Search filter
    if (searchTerm) {
      const term = searchTerm.toLowerCase();
      filtered = filtered.filter(entry => {
        const vuln = entry.vulnerability;
        return (
          (vuln.title?.toLowerCase().includes(term)) ||
          (vuln.description?.toLowerCase().includes(term)) ||
          (vuln.asset?.toLowerCase().includes(term)) ||
          (vuln.vuln_type?.toLowerCase().includes(term))
        );
      });
    }

    // Severity filter
    if (selectedSeverities.length > 0) {
      filtered = filtered.filter(entry => {
        const severity = (entry.vulnerability?.severity || 'medium').toLowerCase();
        return selectedSeverities.includes(severity);
      });
    }

    // Type filter
    if (selectedTypes.length > 0) {
      filtered = filtered.filter(entry => {
        return selectedTypes.includes(entry.vulnerability?.vuln_type);
      });
    }

    // Sorting
    const severityOrder = { critical: 0, high: 1, medium: 2, low: 3, informational: 4 };
    filtered.sort((a, b) => {
      switch (sortBy) {
        case 'date-desc':
          return new Date(b.timestamp || 0) - new Date(a.timestamp || 0);
        case 'date-asc':
          return new Date(a.timestamp || 0) - new Date(b.timestamp || 0);
        case 'severity-desc': {
          const sevA = severityOrder[(a.vulnerability?.severity || 'medium').toLowerCase()] ?? 2;
          const sevB = severityOrder[(b.vulnerability?.severity || 'medium').toLowerCase()] ?? 2;
          return sevA - sevB;
        }
        case 'severity-asc': {
          const sevA = severityOrder[(a.vulnerability?.severity || 'medium').toLowerCase()] ?? 2;
          const sevB = severityOrder[(b.vulnerability?.severity || 'medium').toLowerCase()] ?? 2;
          return sevB - sevA;
        }
        case 'title-asc':
          return (a.vulnerability?.title || '').localeCompare(b.vulnerability?.title || '');
        case 'title-desc':
          return (b.vulnerability?.title || '').localeCompare(a.vulnerability?.title || '');
        default:
          return 0;
      }
    });

    return filtered;
  }, [vulnerabilities, searchTerm, selectedSeverities, selectedTypes, sortBy]);

  // Filter CTF submissions
  const filteredCtf = useMemo(() => {
    if (!searchTerm) return Object.entries(ctfSubmissions);
    const term = searchTerm.toLowerCase();
    return Object.entries(ctfSubmissions).filter(([name, sub]) => {
      return name.toLowerCase().includes(term) || sub.flag?.toLowerCase().includes(term);
    });
  }, [ctfSubmissions, searchTerm]);

  const toggleCard = (id) => {
    setExpandedCards(prev => {
      const next = new Set(prev);
      if (next.has(id)) {
        next.delete(id);
      } else {
        next.add(id);
      }
      return next;
    });
  };

  const expandAll = () => {
    if (activeTab === 'vulns') {
      const allIds = new Set(filteredVulnerabilities.map(v => v.vuln_hash));
      setExpandedCards(allIds);
      setAllExpanded(true);
    }
  };

  const collapseAll = () => {
    setExpandedCards(new Set());
    setAllExpanded(false);
  };

  const ctfCount = Object.keys(ctfSubmissions).length;
  const vulnCount = vulnerabilities.length;
  const totalCount = ctfCount + vulnCount;

  // Severity counts for badges
  const severityCounts = useMemo(() => {
    const counts = { critical: 0, high: 0, medium: 0, low: 0, informational: 0 };
    vulnerabilities.forEach(v => {
      const sev = (v.vulnerability?.severity || 'medium').toLowerCase();
      if (counts[sev] !== undefined) counts[sev]++;
    });
    return counts;
  }, [vulnerabilities]);

  if (loading) {
    return (
      <div className="findings-tab">
        <div className="loading-state">
          <Shield size={48} className="loading-icon" />
          <span>Loading findings...</span>
        </div>
        <style jsx>{`
          .findings-tab {
            padding: 2rem;
          }
          .loading-state {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 1rem;
            padding: 4rem 2rem;
            color: var(--text-muted);
          }
          .loading-icon {
            animation: pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
          }
          @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
          }
        `}</style>
      </div>
    );
  }

  if (error) {
    return (
      <div className="findings-tab">
        <div className="error-state">
          <Shield size={48} className="error-icon" />
          <span>{error}</span>
          <button className="btn btn-primary" onClick={fetchFindings}>
            Retry
          </button>
        </div>
        <style jsx>{`
          .findings-tab {
            padding: 2rem;
          }
          .error-state {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            gap: 1rem;
            padding: 4rem 2rem;
            color: var(--error);
          }
          .error-icon {
            opacity: 0.5;
          }
          .btn {
            margin-top: 0.5rem;
          }
        `}</style>
      </div>
    );
  }

  return (
    <div className="findings-tab">
      <div className="tab-header">
        <div className="tab-title-row">
          <Shield size={24} />
          <h2>Findings</h2>
          {totalCount > 0 && (
            <span className="total-badge">{totalCount}</span>
          )}
        </div>
        <div className="header-actions">
          {vulnCount > 0 && (
            <div className="severity-summary">
              {severityCounts.critical > 0 && (
                <span className="sev-badge critical">{severityCounts.critical} Critical</span>
              )}
              {severityCounts.high > 0 && (
                <span className="sev-badge high">{severityCounts.high} High</span>
              )}
              {severityCounts.medium > 0 && (
                <span className="sev-badge medium">{severityCounts.medium} Medium</span>
              )}
              {severityCounts.low > 0 && (
                <span className="sev-badge low">{severityCounts.low} Low</span>
              )}
            </div>
          )}
          <button
            className="btn btn-secondary"
            onClick={async () => {
              try {
                await api.downloadSarif(sessionId);
              } catch (err) {
                console.error("Failed to download SARIF", err);
              }
            }}
            title="Download SARIF report"
          >
            <Download size={14} />
            <span>Export SARIF</span>
          </button>
        </div>
      </div>

      <div className="tab-nav">
        <button
          className={`tab-btn ${activeTab === 'vulns' ? 'active' : ''}`}
          onClick={() => setActiveTab('vulns')}
        >
          <AlertTriangle size={16} />
          <span>Vulnerabilities</span>
          {vulnCount > 0 && <span className="tab-count">{vulnCount}</span>}
        </button>
        <button
          className={`tab-btn ${activeTab === 'ctf' ? 'active' : ''}`}
          onClick={() => setActiveTab('ctf')}
        >
          <Flag size={16} />
          <span>CTF Flags</span>
          {ctfCount > 0 && <span className="tab-count success">{ctfCount}</span>}
        </button>
      </div>

      <FilterBar
        searchTerm={searchTerm}
        onSearchChange={setSearchTerm}
        selectedSeverities={selectedSeverities}
        onSeverityChange={setSelectedSeverities}
        selectedTypes={selectedTypes}
        onTypeChange={setSelectedTypes}
        availableTypes={availableTypes}
        sortBy={sortBy}
        onSortChange={setSortBy}
        findingType={activeTab}
      />

      {activeTab === 'vulns' && filteredVulnerabilities.length > 0 && (
        <div className="action-bar">
          <span className="result-count">
            Showing {filteredVulnerabilities.length} of {vulnCount} vulnerabilities
          </span>
          <div className="expand-controls">
            <button
              className="btn-text"
              onClick={expandAll}
              disabled={allExpanded}
            >
              <ChevronsDown size={14} />
              Expand All
            </button>
            <button
              className="btn-text"
              onClick={collapseAll}
              disabled={expandedCards.size === 0}
            >
              <ChevronsUp size={14} />
              Collapse All
            </button>
          </div>
        </div>
      )}

      <div className="findings-content">
        {activeTab === 'vulns' && (
          <>
            {filteredVulnerabilities.length === 0 ? (
              <div className="empty-state">
                {vulnCount === 0 ? (
                  <>
                    <AlertTriangle size={48} />
                    <span>No vulnerabilities found yet</span>
                  </>
                ) : (
                  <>
                    <Search size={48} />
                    <span>No vulnerabilities match your filters</span>
                    <button className="btn-text" onClick={() => {
                      setSearchTerm('');
                      setSelectedSeverities([]);
                      setSelectedTypes([]);
                    }}>
                      Clear filters
                    </button>
                  </>
                )}
              </div>
            ) : (
              <div className="findings-grid">
                {filteredVulnerabilities.map((entry) => (
                  <VulnerabilityFindingCard
                    key={entry.vuln_hash}
                    entry={entry}
                    expanded={expandedCards.has(entry.vuln_hash)}
                    onToggle={() => toggleCard(entry.vuln_hash)}
                    onCopy={() => {}}
                  />
                ))}
              </div>
            )}
          </>
        )}

        {activeTab === 'ctf' && (
          <>
            {filteredCtf.length === 0 ? (
              <div className="empty-state">
                {ctfCount === 0 ? (
                  <>
                    <Flag size={48} />
                    <span>No CTF flags submitted yet</span>
                  </>
                ) : (
                  <>
                    <Search size={48} />
                    <span>No flags match your search</span>
                    <button className="btn-text" onClick={() => setSearchTerm('')}>
                      Clear search
                    </button>
                  </>
                )}
              </div>
            ) : (
              <div className="findings-grid ctf-grid">
                {filteredCtf.map(([name, submission]) => (
                  <CtfFindingCard
                    key={name}
                    challengeName={name}
                    submission={submission}
                    onCopy={() => {}}
                  />
                ))}
              </div>
            )}
          </>
        )}
      </div>

      <style jsx>{`
        .findings-tab {
          padding: 1.5rem;
        }
        .tab-header {
          display: flex;
          align-items: flex-start;
          justify-content: space-between;
          margin-bottom: 1.5rem;
          flex-wrap: wrap;
          gap: 1rem;
        }
        .tab-title-row {
          display: flex;
          align-items: center;
          gap: 0.75rem;
        }
        .tab-title-row h2 {
          font-size: 1.5rem;
          font-weight: 700;
          margin: 0;
        }
        .total-badge {
          background: var(--accent-primary);
          color: white;
          font-size: 0.8rem;
          font-weight: 700;
          padding: 4px 10px;
          border-radius: 99px;
        }
        .header-actions {
          display: flex;
          align-items: center;
          gap: 1rem;
          flex-wrap: wrap;
        }
        .severity-summary {
          display: flex;
          gap: 0.5rem;
          flex-wrap: wrap;
        }
        .sev-badge {
          font-size: 0.7rem;
          font-weight: 600;
          padding: 4px 8px;
          border-radius: 4px;
        }
        .sev-badge.critical {
          background: rgba(239, 68, 68, 0.15);
          color: #ef4444;
        }
        .sev-badge.high {
          background: rgba(249, 115, 22, 0.15);
          color: #f97316;
        }
        .sev-badge.medium {
          background: rgba(245, 158, 11, 0.15);
          color: #f59e0b;
        }
        .sev-badge.low {
          background: rgba(16, 185, 129, 0.15);
          color: #10b981;
        }
        .btn {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.5rem 1rem;
          border-radius: var(--radius-sm);
          font-size: 0.85rem;
          cursor: pointer;
          transition: all 0.2s;
        }
        .btn-primary {
          background: var(--accent-primary);
          color: white;
          border: none;
        }
        .btn-primary:hover {
          background: var(--accent-secondary);
        }
        .btn-secondary {
          background: rgba(255, 255, 255, 0.1);
          color: var(--text-primary);
          border: 1px solid var(--border-color);
        }
        .btn-secondary:hover {
          border-color: var(--accent-primary);
          background: rgba(255, 255, 255, 0.15);
        }
        .tab-nav {
          display: flex;
          gap: 0.5rem;
          margin-bottom: 1.5rem;
          border-bottom: 1px solid var(--border-color);
          padding-bottom: 0.5rem;
        }
        .tab-btn {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.75rem 1.25rem;
          border: none;
          background: none;
          color: var(--text-muted);
          font-size: 0.95rem;
          cursor: pointer;
          border-radius: var(--radius-sm);
          transition: all 0.2s;
        }
        .tab-btn:hover {
          color: var(--text-primary);
          background: rgba(255, 255, 255, 0.05);
        }
        .tab-btn.active {
          color: var(--text-primary);
          background: var(--bg-tertiary);
        }
        .tab-count {
          background: rgba(239, 68, 68, 0.2);
          color: var(--error);
          font-size: 0.7rem;
          font-weight: 700;
          padding: 2px 8px;
          border-radius: 99px;
        }
        .tab-count.success {
          background: rgba(16, 185, 129, 0.2);
          color: var(--success);
        }
        .action-bar {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 1rem;
          padding: 0.5rem 0;
        }
        .result-count {
          font-size: 0.85rem;
          color: var(--text-muted);
        }
        .expand-controls {
          display: flex;
          gap: 1rem;
        }
        .btn-text {
          display: flex;
          align-items: center;
          gap: 0.375rem;
          background: none;
          border: none;
          color: var(--accent-primary);
          font-size: 0.85rem;
          cursor: pointer;
          padding: 0.25rem 0.5rem;
          border-radius: var(--radius-sm);
          transition: all 0.2s;
        }
        .btn-text:hover:not(:disabled) {
          background: rgba(59, 130, 246, 0.1);
        }
        .btn-text:disabled {
          color: var(--text-muted);
          cursor: not-allowed;
        }
        .findings-content {
          min-height: 300px;
        }
        .findings-grid {
          display: flex;
          flex-direction: column;
          gap: 1rem;
        }
        .findings-grid.ctf-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
        }
        .empty-state {
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          gap: 1rem;
          padding: 4rem 2rem;
          color: var(--text-muted);
          border: 1px dashed var(--border-color);
          border-radius: var(--radius-md);
          background: rgba(0, 0, 0, 0.2);
        }
        .empty-state svg {
          opacity: 0.3;
        }

        @media (max-width: 768px) {
          .findings-tab {
            padding: 1rem;
          }
          .tab-header {
            flex-direction: column;
            align-items: flex-start;
          }
          .severity-summary {
            order: 1;
            width: 100%;
          }
          .findings-grid.ctf-grid {
            grid-template-columns: 1fr;
          }
        }
      `}</style>
    </div>
  );
};

export default FindingsTab;
