import React, { useState } from 'react';
import { Search, Filter, X, ArrowUpDown } from 'lucide-react';
import { SEVERITY_LEVELS, SEVERITY_COLORS } from './constants';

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

export default FilterBar;
