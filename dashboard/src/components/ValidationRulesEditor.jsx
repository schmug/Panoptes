import React, { useState, useEffect, useMemo } from 'react';
import { FileText, Save, Trash2, Plus, RefreshCw } from 'lucide-react';
import * as api from '../api';

const ValidationRulesEditor = () => {
  const [rules, setRules] = useState([]);
  const [selectedRule, setSelectedRule] = useState(null);
  const [content, setContent] = useState('');
  const [isNew, setIsNew] = useState(false);
  const [newVulnType, setNewVulnType] = useState('');
  const [status, setStatus] = useState('');

  const refreshRules = () => {
    api.listValidationRules()
      .then(data => setRules(data.rules || []))
      .catch(err => {
        setStatus(`Error loading rules: ${err.message}`);
      });
  };

  useEffect(() => {
    refreshRules();
  }, []);

  useEffect(() => {
    if (selectedRule) {
      if (isNew) {
        setTimeout(() => {
          setContent(JSON.stringify({
            vuln_type: '',
            required_evidence: ['proof_of_concept'],
            forbidden_patterns: [],
            minimum_severity: 'low',
            require_reproduction: true,
            auto_reject_conditions: [],
            custom_checks: {}
          }, null, 2));
          setNewVulnType('');
        }, 0);
      } else {
        api.getValidationRule(selectedRule.vuln_type)
          .then(data => {
            setContent(JSON.stringify(data, null, 2));
          })
          .catch(err => {
            setStatus(`Error loading rule: ${err.message}`);
          });
      }
    } else {
      setTimeout(() => setContent(''), 0);
    }
  }, [selectedRule, isNew]);

  const { parsedRule, parseError } = useMemo(() => {
    if (!content.trim()) {
      return { parsedRule: null, parseError: '' };
    }

    try {
      const parsed = JSON.parse(content);

      // Validate required fields
      if (!parsed.vuln_type && !isNew) {
        return { parsedRule: null, parseError: 'Missing vuln_type field' };
      }

      return { parsedRule: parsed, parseError: '' };
    } catch (err) {
      return { parsedRule: null, parseError: err instanceof Error ? err.message : String(err) };
    }
  }, [content, isNew]);

  const handleSave = async () => {
    try {
      if (!parsedRule) {
        setStatus('Cannot save: Invalid JSON');
        return;
      }

      if (isNew) {
        if (!newVulnType.trim()) {
          setStatus('Please enter a vulnerability type');
          return;
        }
        await api.createValidationRule(newVulnType, parsedRule);
        setStatus('Created successfully');
        setIsNew(false);
        refreshRules();
        // Select the newly created rule
        setTimeout(() => {
          const newRule = { vuln_type: newVulnType, ...parsedRule };
          setSelectedRule(newRule);
        }, 100);
      } else {
        await api.updateValidationRule(selectedRule.vuln_type, parsedRule);
        setStatus('Saved successfully');
        refreshRules();
      }
      setTimeout(() => setStatus(''), 3000);
    } catch (err) {
      setStatus(`Error saving: ${err.message}`);
    }
  };

  const handleDelete = async () => {
    if (!confirm(`Are you sure you want to delete the rule for ${selectedRule.vuln_type}?`)) return;
    try {
      await api.deleteValidationRule(selectedRule.vuln_type);
      setStatus('Deleted successfully');
      setSelectedRule(null);
      refreshRules();
      setTimeout(() => setStatus(''), 3000);
    } catch (err) {
      setStatus(`Error deleting: ${err.message}`);
    }
  };

  const handleReload = async () => {
    try {
      await api.reloadValidationRules();
      setStatus('Rules reloaded from disk');
      refreshRules();
      setTimeout(() => setStatus(''), 3000);
    } catch (err) {
      setStatus(`Error reloading: ${err.message}`);
    }
  };

  const severityLevels = ['low', 'medium', 'high', 'critical'];

  return (
    <div className="validation-rules-editor">
      <div className="editor-sidebar card">
        <div className="sidebar-header-action">
          <h3>Validation Rules</h3>
          <div className="action-buttons">
            <button className="btn-icon" onClick={handleReload} title="Reload from disk">
              <RefreshCw size={16} />
            </button>
            <button className="btn-icon" onClick={() => { setIsNew(true); setSelectedRule({}); }}>
              <Plus size={18} />
            </button>
          </div>
        </div>
        <div className="rules-list">
          {rules.map(rule => (
            <button
              key={rule.vuln_type}
              className={`rule-item ${selectedRule?.vuln_type === rule.vuln_type ? 'selected' : ''}`}
              onClick={() => { setIsNew(false); setSelectedRule(rule); }}
            >
              <FileText size={14} />
              <span>{rule.vuln_type}</span>
              {rule.vuln_type === 'default' && (
                <span className="badge-default">DEFAULT</span>
              )}
            </button>
          ))}
        </div>
      </div>

      <div className="editor-main card">
        {selectedRule || isNew ? (
          <>
            <div className="editor-toolbar">
              <div className="path-display">
                {isNew ? (
                  <input
                    type="text"
                    value={newVulnType}
                    onChange={(e) => setNewVulnType(e.target.value)}
                    placeholder="vulnerability_type"
                    className="path-input"
                  />
                ) : (
                  <span>{selectedRule?.vuln_type}</span>
                )}
              </div>
              <div className="actions">
                <span className="status-msg">{status}</span>
                {!isNew && selectedRule?.vuln_type !== 'default' && (
                  <button className="btn-icon danger" onClick={handleDelete}>
                    <Trash2 size={18} />
                  </button>
                )}
                <button className="btn btn-primary" onClick={handleSave}>
                  <Save size={16} />
                  <span>Save</span>
                </button>
              </div>
            </div>

            <div className="visual-config">
              <div className="visual-header">
                <h4>Visual Editor</h4>
                {parseError && (
                  <span className="parse-error">Invalid JSON: {parseError}</span>
                )}
              </div>
              <div className="visual-grid">
                {parsedRule && (
                  <>
                    <div className="form-group">
                      <label>Minimum Severity</label>
                      <select
                        value={parsedRule.minimum_severity || 'low'}
                        onChange={(e) => {
                          const updated = { ...parsedRule, minimum_severity: e.target.value };
                          setContent(JSON.stringify(updated, null, 2));
                        }}
                        disabled={!!parseError}
                      >
                        {severityLevels.map(level => (
                          <option key={level} value={level}>{level.toUpperCase()}</option>
                        ))}
                      </select>
                      <span className="hint">Minimum severity level to accept this vulnerability type</span>
                    </div>

                    <div className="form-group checkbox">
                      <label>
                        <input
                          type="checkbox"
                          checked={parsedRule.require_reproduction ?? true}
                          onChange={(e) => {
                            const updated = { ...parsedRule, require_reproduction: e.target.checked };
                            setContent(JSON.stringify(updated, null, 2));
                          }}
                          disabled={!!parseError}
                        />
                        <span>Require Reproduction</span>
                      </label>
                      <span className="hint">Whether Phase 2 must reproduce the vulnerability</span>
                    </div>
                  </>
                )}
              </div>
            </div>

            <div className="editor-content">
              <div className="editor-header">
                <h4>Rule Configuration (JSON)</h4>
                <span className="hint">Edit the full rule configuration below</span>
              </div>
              <textarea
                value={content}
                onChange={(e) => setContent(e.target.value)}
                className="code-editor"
                spellCheck={false}
              />
            </div>
          </>
        ) : (
          <div className="empty-state">
            <FileText size={48} />
            <p>Select a rule to edit or create a new one</p>
          </div>
        )}
      </div>

      <style jsx>{`
        .validation-rules-editor {
          display: flex;
          gap: 1rem;
          height: calc(100vh - 200px);
          min-height: 500px;
        }

        .editor-sidebar {
          width: 280px;
          display: flex;
          flex-direction: column;
          overflow: hidden;
        }

        .sidebar-header-action {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 1rem;
          border-bottom: 1px solid var(--border);
        }

        .sidebar-header-action h3 {
          margin: 0;
          font-size: 1rem;
        }

        .action-buttons {
          display: flex;
          gap: 0.5rem;
        }

        .rules-list {
          flex: 1;
          overflow-y: auto;
          padding: 0.5rem;
        }

        .rule-item {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          width: 100%;
          padding: 0.75rem;
          border: none;
          background: transparent;
          color: var(--text);
          text-align: left;
          border-radius: 4px;
          cursor: pointer;
          transition: background 0.2s;
        }

        .rule-item:hover {
          background: var(--bg-hover);
        }

        .rule-item.selected {
          background: var(--primary);
          color: white;
        }

        .rule-item span {
          flex: 1;
          font-family: 'Monaco', 'Menlo', monospace;
          font-size: 0.875rem;
        }

        .badge-default {
          font-size: 0.625rem;
          padding: 0.125rem 0.375rem;
          background: var(--warning);
          color: white;
          border-radius: 3px;
          font-weight: 600;
        }

        .editor-main {
          flex: 1;
          display: flex;
          flex-direction: column;
          overflow: hidden;
        }

        .editor-toolbar {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 1rem;
          border-bottom: 1px solid var(--border);
        }

        .path-display {
          font-family: 'Monaco', 'Menlo', monospace;
          font-size: 0.875rem;
          color: var(--text-secondary);
        }

        .path-input {
          font-family: 'Monaco', 'Menlo', monospace;
          font-size: 0.875rem;
          padding: 0.5rem;
          border: 1px solid var(--border);
          border-radius: 4px;
          background: var(--bg);
          color: var(--text);
          width: 300px;
        }

        .actions {
          display: flex;
          align-items: center;
          gap: 0.75rem;
        }

        .status-msg {
          font-size: 0.875rem;
          color: var(--success);
        }

        .visual-config {
          padding: 1rem;
          border-bottom: 1px solid var(--border);
        }

        .visual-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 1rem;
        }

        .visual-header h4 {
          margin: 0;
          font-size: 0.875rem;
          font-weight: 600;
          color: var(--text-secondary);
        }

        .parse-error {
          font-size: 0.75rem;
          color: var(--danger);
        }

        .visual-grid {
          display: grid;
          grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
          gap: 1rem;
        }

        .form-group {
          display: flex;
          flex-direction: column;
          gap: 0.25rem;
        }

        .form-group label {
          font-size: 0.875rem;
          font-weight: 500;
          color: var(--text);
        }

        .form-group select,
        .form-group input[type="text"] {
          padding: 0.5rem;
          border: 1px solid var(--border);
          border-radius: 4px;
          background: var(--bg);
          color: var(--text);
          font-size: 0.875rem;
        }

        .form-group.checkbox {
          flex-direction: row;
          align-items: center;
        }

        .form-group.checkbox label {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          cursor: pointer;
        }

        .form-group.checkbox input[type="checkbox"] {
          width: 1rem;
          height: 1rem;
          cursor: pointer;
        }

        .hint {
          font-size: 0.75rem;
          color: var(--text-secondary);
          font-style: italic;
        }

        .editor-content {
          flex: 1;
          display: flex;
          flex-direction: column;
          overflow: hidden;
          padding: 1rem;
        }

        .editor-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 0.5rem;
        }

        .editor-header h4 {
          margin: 0;
          font-size: 0.875rem;
          font-weight: 600;
        }

        .code-editor {
          flex: 1;
          font-family: 'Monaco', 'Menlo', monospace;
          font-size: 0.875rem;
          padding: 1rem;
          border: 1px solid var(--border);
          border-radius: 4px;
          background: var(--bg);
          color: var(--text);
          resize: none;
          overflow: auto;
        }

        .empty-state {
          flex: 1;
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          color: var(--text-secondary);
        }

        .empty-state svg {
          margin-bottom: 1rem;
          opacity: 0.3;
        }

        .btn-icon {
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 0.5rem;
          border: none;
          background: transparent;
          color: var(--text);
          border-radius: 4px;
          cursor: pointer;
          transition: background 0.2s;
        }

        .btn-icon:hover {
          background: var(--bg-hover);
        }

        .btn-icon.danger:hover {
          background: var(--danger);
          color: white;
        }

        .btn {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          padding: 0.5rem 1rem;
          border: none;
          border-radius: 4px;
          font-size: 0.875rem;
          font-weight: 500;
          cursor: pointer;
          transition: all 0.2s;
        }

        .btn-primary {
          background: var(--primary);
          color: white;
        }

        .btn-primary:hover {
          opacity: 0.9;
        }
      `}</style>
    </div>
  );
};

export default ValidationRulesEditor;
