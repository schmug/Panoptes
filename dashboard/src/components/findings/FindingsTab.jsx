import React, { useState, useEffect, useCallback, useRef, useMemo } from 'react';
import {
  Shield, AlertTriangle, Flag, Search, ChevronsDown, ChevronsUp, Download
} from 'lucide-react';
import * as api from '../../api';
import CtfFindingCard from './CtfFindingCard';
import VulnerabilityFindingCard from './VulnerabilityFindingCard';
import FilterBar from './FilterBar';
import { SEVERITY_COLORS } from './constants';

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
