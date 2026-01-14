import React, { useState, useEffect, useCallback, useRef, useMemo } from 'react';
import { Shield, AlertTriangle, ChevronDown, ChevronUp, ChevronRight, Clock, Flag, Search, Filter, X, ArrowUpDown } from 'lucide-react';
import * as api from '../api';

const SEVERITY_OPTIONS = [
  { value: 'all', label: 'All Severity' },
  { value: 'critical', label: 'Critical' },
  { value: 'high', label: 'High' },
  { value: 'medium', label: 'Medium' },
  { value: 'low', label: 'Low' },
  { value: 'informational', label: 'Info' },
];

const SOURCE_OPTIONS = [
  { value: 'all', label: 'All Sources' },
  { value: 'nuclei', label: 'Nuclei' },
  { value: 'metasploit', label: 'Metasploit' },
  { value: 'artemis', label: 'Artemis' },
  { value: 'ctf', label: 'CTF' },
];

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

// Severity order for sorting (higher = more severe)
const SEVERITY_ORDER = {
  critical: 5,
  high: 4,
  medium: 3,
  low: 2,
  informational: 1
};

const SORT_OPTIONS = [
  { value: 'date', label: 'Date' },
  { value: 'severity', label: 'Severity' },
  { value: 'source', label: 'Source' },
  { value: 'target', label: 'Target' },
];

const AggregatedFindingsPanel = ({ sessionId }) => {
  const [findings, setFindings] = useState([]);
  const [counts, setCounts] = useState({ total: 0, ctf: 0, vulnerabilities: 0, bySeverity: {} });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const isMountedRef = useRef(true);

  // Filter state
  const [severityFilter, setSeverityFilter] = useState('all');
  const [sourceFilter, setSourceFilter] = useState('all');
  const [targetSearch, setTargetSearch] = useState('');

  // Sort state
  const [sortField, setSortField] = useState('date');
  const [sortDirection, setSortDirection] = useState('desc');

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

  // Filter and sort findings
  const filteredFindings = useMemo(() => {
    // First, filter findings
    const filtered = findings.filter(finding => {
      // Severity filter
      if (severityFilter !== 'all') {
        const findingSeverity = finding.severity || 'medium';
        if (findingSeverity !== severityFilter) {
          return false;
        }
      }

      // Source filter
      if (sourceFilter !== 'all') {
        const findingSource = finding.source || 'artemis';
        if (findingSource !== sourceFilter) {
          return false;
        }
      }

      // Target search (case-insensitive)
      if (targetSearch.trim()) {
        const query = targetSearch.toLowerCase();
        const searchableFields = [
          finding.target,
          finding.title,
        ].filter(Boolean);

        return searchableFields.some(field =>
          field.toLowerCase().includes(query)
        );
      }

      return true;
    });

    // Then, sort the filtered results
    return filtered.sort((a, b) => {
      let comparison = 0;

      switch (sortField) {
        case 'severity': {
          const severityA = SEVERITY_ORDER[a.severity] || SEVERITY_ORDER.medium;
          const severityB = SEVERITY_ORDER[b.severity] || SEVERITY_ORDER.medium;
          comparison = severityA - severityB;
          break;
        }
        case 'date': {
          const dateA = a.timestamp ? new Date(a.timestamp).getTime() : 0;
          const dateB = b.timestamp ? new Date(b.timestamp).getTime() : 0;
          comparison = dateA - dateB;
          break;
        }
        case 'source': {
          const sourceA = (a.source || 'artemis').toLowerCase();
          const sourceB = (b.source || 'artemis').toLowerCase();
          comparison = sourceA.localeCompare(sourceB);
          break;
        }
        case 'target': {
          const targetA = (a.target || '').toLowerCase();
          const targetB = (b.target || '').toLowerCase();
          comparison = targetA.localeCompare(targetB);
          break;
        }
        default:
          comparison = 0;
      }

      // Apply sort direction
      return sortDirection === 'asc' ? comparison : -comparison;
    });
  }, [findings, severityFilter, sourceFilter, targetSearch, sortField, sortDirection]);

  // Handle sort header click
  const handleSortClick = (field) => {
    if (sortField === field) {
      // Toggle direction if same field
      setSortDirection(prev => prev === 'asc' ? 'desc' : 'asc');
    } else {
      // Set new field with default direction
      setSortField(field);
      setSortDirection(field === 'severity' || field === 'date' ? 'desc' : 'asc');
    }
  };

  const clearFilters = () => {
    setSeverityFilter('all');
    setSourceFilter('all');
    setTargetSearch('');
  };

  const hasActiveFilters = severityFilter !== 'all' || sourceFilter !== 'all' || targetSearch.trim();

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
        <span className="result-count">
          {filteredFindings.length} of {findings.length} finding{findings.length !== 1 ? 's' : ''}
        </span>
      </div>

      <div className="filter-bar">
        <div className="search-input-wrapper">
          <Search size={14} className="search-icon" />
          <input
            type="text"
            className="search-input"
            placeholder="Search targets..."
            value={targetSearch}
            onChange={(e) => setTargetSearch(e.target.value)}
          />
          {targetSearch && (
            <button
              className="clear-search-btn"
              onClick={() => setTargetSearch('')}
              aria-label="Clear search"
            >
              <X size={12} />
            </button>
          )}
        </div>

        <div className="filter-dropdown-wrapper">
          <Filter size={14} className="filter-icon" />
          <select
            className="filter-dropdown"
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
          >
            {SEVERITY_OPTIONS.map(option => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-dropdown-wrapper">
          <select
            className="filter-dropdown source-dropdown"
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value)}
          >
            {SOURCE_OPTIONS.map(option => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        {hasActiveFilters && (
          <button className="clear-filters-btn" onClick={clearFilters}>
            <X size={12} />
            Clear
          </button>
        )}
      </div>

      <div className="sort-bar">
        <span className="sort-label">Sort by:</span>
        {SORT_OPTIONS.map(option => (
          <button
            key={option.value}
            className={`sort-header ${sortField === option.value ? 'active' : ''}`}
            onClick={() => handleSortClick(option.value)}
          >
            {option.label}
            {sortField === option.value ? (
              sortDirection === 'asc' ? (
                <ChevronUp size={12} />
              ) : (
                <ChevronDown size={12} />
              )
            ) : (
              <ArrowUpDown size={12} className="sort-icon-inactive" />
            )}
          </button>
        ))}
      </div>

      <div className="findings-content card">
        {filteredFindings.length === 0 ? (
          <div className="no-results">
            <p>No findings match your filters</p>
            {hasActiveFilters && (
              <button className="btn-link" onClick={clearFilters}>
                Clear filters
              </button>
            )}
          </div>
        ) : filteredFindings.map((finding, idx) => {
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

      <style jsx="true">{`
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
          align-items: center;
          flex-wrap: wrap;
        }
        .result-count {
          margin-left: auto;
          font-size: 0.75rem;
          color: var(--text-muted);
        }
        .filter-bar {
          display: flex;
          gap: 8px;
          margin-bottom: 12px;
          flex-wrap: wrap;
          align-items: center;
        }
        .search-input-wrapper {
          position: relative;
          flex: 1;
          min-width: 140px;
          max-width: 200px;
        }
        .search-icon {
          position: absolute;
          left: 8px;
          top: 50%;
          transform: translateY(-50%);
          color: var(--text-muted);
          pointer-events: none;
        }
        .search-input {
          width: 100%;
          padding: 0.4rem 1.8rem 0.4rem 1.8rem;
          border: 1px solid var(--border-color);
          border-radius: var(--radius-sm);
          background: var(--bg-secondary);
          color: var(--text-primary);
          font-size: 0.8rem;
          transition: border-color 0.2s, box-shadow 0.2s;
        }
        .search-input:focus {
          outline: none;
          border-color: var(--accent-primary);
          box-shadow: 0 0 0 2px var(--accent-glow);
        }
        .search-input::placeholder {
          color: var(--text-muted);
        }
        .clear-search-btn {
          position: absolute;
          right: 6px;
          top: 50%;
          transform: translateY(-50%);
          padding: 2px;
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
          left: 8px;
          color: var(--text-muted);
          pointer-events: none;
        }
        .filter-dropdown {
          padding: 0.4rem 1.5rem 0.4rem 1.8rem;
          border: 1px solid var(--border-color);
          border-radius: var(--radius-sm);
          background: var(--bg-secondary);
          color: var(--text-primary);
          font-size: 0.8rem;
          cursor: pointer;
          transition: border-color 0.2s;
          appearance: none;
          background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10' viewBox='0 0 24 24' fill='none' stroke='%236b7280' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
          background-repeat: no-repeat;
          background-position: right 6px center;
        }
        .filter-dropdown.source-dropdown {
          padding-left: 0.6rem;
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
          gap: 4px;
          padding: 0.35rem 0.5rem;
          border-radius: var(--radius-sm);
          font-size: 0.75rem;
          color: var(--text-secondary);
          transition: color 0.2s, background 0.2s;
        }
        .clear-filters-btn:hover {
          color: var(--text-primary);
          background: rgba(255, 255, 255, 0.05);
        }
        .sort-bar {
          display: flex;
          align-items: center;
          gap: 6px;
          margin-bottom: 12px;
          flex-wrap: wrap;
        }
        .sort-label {
          font-size: 0.75rem;
          color: var(--text-muted);
          margin-right: 4px;
        }
        .sort-header {
          display: flex;
          align-items: center;
          gap: 4px;
          padding: 4px 8px;
          font-size: 0.75rem;
          border-radius: var(--radius-sm);
          color: var(--text-secondary);
          background: transparent;
          border: 1px solid transparent;
          cursor: pointer;
          transition: all 0.2s;
        }
        .sort-header:hover {
          color: var(--text-primary);
          background: rgba(255, 255, 255, 0.05);
          border-color: var(--border-color);
        }
        .sort-header.active {
          color: var(--accent-primary);
          background: rgba(59, 130, 246, 0.1);
          border-color: var(--accent-primary);
        }
        .sort-icon-inactive {
          opacity: 0.4;
        }
        .no-results {
          text-align: center;
          padding: 2rem 1rem;
          color: var(--text-muted);
        }
        .no-results p {
          margin-bottom: 0.75rem;
          font-size: 0.85rem;
        }
        .btn-link {
          color: var(--accent-primary);
          font-size: 0.8rem;
          transition: color 0.2s;
        }
        .btn-link:hover {
          color: var(--accent-secondary);
          text-decoration: underline;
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
