import React, { useState, useEffect, useMemo } from 'react';
import { FileText, Save, Trash2, Plus } from 'lucide-react';
import * as api from '../api';

const ConfigEditor = () => {
  const [configs, setConfigs] = useState([]);
  const [selectedPath, setSelectedPath] = useState(null);
  const [content, setContent] = useState('');
  const [isNew, setIsNew] = useState(false);
  const [newPath, setNewPath] = useState('');
  const [status, setStatus] = useState('');

  const refreshConfigs = () => {
    api.listConfigs().then(setConfigs).catch(console.error);
  };

  useEffect(() => {
    refreshConfigs();
  }, []);

  useEffect(() => {
    if (selectedPath) {
      if (isNew) {
        setTimeout(() => {
            setContent('{}');
            setNewPath('configs/new_config.yaml');
        }, 0);
      } else {
        api.getConfig(selectedPath).then(data => {
            setContent(JSON.stringify(data, null, 2));
        }).catch(err => {
            console.error(err);
            setStatus(`Error loading config: ${err.message}`);
        });
      }
    } else {
        setTimeout(() => setContent(''), 0);
    }
  }, [selectedPath, isNew]);

  const { parsedConfig, parseError } = useMemo(() => {
    if (!content.trim()) {
      return { parsedConfig: null, parseError: '' };
    }

    try {
      return { parsedConfig: JSON.parse(content), parseError: '' };
    } catch (err) {
      return { parsedConfig: null, parseError: err instanceof Error ? err.message : String(err) };
    }
  }, [content]);

  const updateParsedConfig = (updater) => {
    if (!parsedConfig || typeof parsedConfig !== 'object' || Array.isArray(parsedConfig)) {
      setStatus('Visual controls require a JSON object configuration.');
      return;
    }
    const nextConfig = JSON.parse(JSON.stringify(parsedConfig));
    updater(nextConfig);
    setContent(JSON.stringify(nextConfig, null, 2));
  };

  const todoMaxTokens = parsedConfig?.todo_generation?.max_tokens ?? '';
  const webSearchSetting = parsedConfig?.tools?.web_search;
  const webSearchEnabled = typeof webSearchSetting === 'boolean'
    ? webSearchSetting
    : (typeof webSearchSetting === 'object' && webSearchSetting !== null
        ? webSearchSetting.enabled ?? true
        : true);

  const handleTodoMaxTokensChange = (value) => {
    updateParsedConfig((draft) => {
      const parsedValue = value === '' ? null : Number(value);
      if (!draft.todo_generation || typeof draft.todo_generation !== 'object') {
        draft.todo_generation = {};
      }
      if (!parsedValue || Number.isNaN(parsedValue) || parsedValue <= 0) {
        delete draft.todo_generation.max_tokens;
        if (Object.keys(draft.todo_generation).length === 0) {
          delete draft.todo_generation;
        }
        return;
      }
      draft.todo_generation.max_tokens = Math.floor(parsedValue);
    });
  };

  const handleWebSearchToggle = (checked) => {
    updateParsedConfig((draft) => {
      if (!draft.tools || typeof draft.tools !== 'object') {
        draft.tools = {};
      }
      draft.tools.web_search = checked;
    });
  };

  const handleSave = async () => {
    try {
        const parsedContext = JSON.parse(content);
        if (isNew) {
            await api.createConfig(newPath, parsedContext);
            setStatus('Created successfully');
            setIsNew(false);
            setSelectedPath(newPath);
        } else {
            await api.updateConfig(selectedPath, parsedContext);
            setStatus('Saved successfully');
        }
        refreshConfigs();
        setTimeout(() => setStatus(''), 3000);
    } catch (err) {
        setStatus(`Error saving: ${err.message}`);
    }
  };

  const handleDelete = async () => {
    if (!confirm('Are you sure you want to delete this config?')) return;
    try {
        await api.deleteConfig(selectedPath);
        setStatus('Deleted successfully');
        setSelectedPath(null);
        refreshConfigs();
        setTimeout(() => setStatus(''), 3000);
    } catch (err) {
        setStatus(`Error deleting: ${err.message}`);
    }
  };

  return (
    <div className="config-editor">
      <div className="editor-sidebar card">
        <div className="sidebar-header-action">
            <h3>Configurations</h3>
            <button className="btn-icon" onClick={() => { setIsNew(true); setSelectedPath('new'); }}>
                <Plus size={18} />
            </button>
        </div>
        <div className="config-list">
            {configs.map(path => (
                <button 
                    key={path}
                    className={`config-item ${selectedPath === path ? 'selected' : ''}`}
                    onClick={() => { setIsNew(false); setSelectedPath(path); }}
                >
                    <FileText size={14} />
                    <span>{path}</span>
                </button>
            ))}
        </div>
      </div>

      <div className="editor-main card">
        {selectedPath ? (
            <>
                <div className="editor-toolbar">
                    <div className="path-display">
                        {isNew ? (
                            <input 
                                type="text" 
                                value={newPath} 
                                onChange={(e) => setNewPath(e.target.value)} 
                                className="path-input"
                            />
                        ) : (
                            <span>{selectedPath}</span>
                        )}
                    </div>
                    <div className="actions">
                        <span className="status-msg">{status}</span>
                        {!isNew && (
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
                    <h4>Visual Fixes</h4>
                    {parseError && (
                      <span className="parse-error">Invalid JSON: {parseError}</span>
                    )}
                  </div>
                  <div className="visual-grid">
                    <div className="form-group">
                      <label>TODO generation max tokens</label>
                      <input
                        type="number"
                        min="1"
                        value={todoMaxTokens}
                        onChange={(e) => handleTodoMaxTokensChange(e.target.value)}
                        disabled={!!parseError || !parsedConfig}
                      />
                      <span className="hint">Lower this if OpenRouter returns token budget errors.</span>
                    </div>
                    <div className="form-group checkbox">
                      <label>Enable web search tool</label>
                      <input
                        type="checkbox"
                        checked={webSearchEnabled}
                        onChange={(e) => handleWebSearchToggle(e.target.checked)}
                        disabled={!!parseError || !parsedConfig}
                      />
                      <span className="hint">Requires an OpenAI key in Settings.</span>
                    </div>
                  </div>
                </div>
                <textarea 
                    className="code-editor"
                    value={content}
                    onChange={(e) => setContent(e.target.value)}
                    spellCheck="false"
                />
            </>
        ) : (
            <div className="empty-state">Select a configuration to edit</div>
        )}
      </div>

      <style jsx>{`
        .config-editor { display: grid; grid-template-columns: 280px 1fr; gap: 1.5rem; height: 100%; }
        .editor-sidebar { display: flex; flex-direction: column; overflow: hidden; min-width: 0; }
        .sidebar-header-action { display: flex; justify-content: space-between; align-items: center; padding-bottom: 1rem; margin-bottom: 0.5rem; border-bottom: 1px solid var(--border-color); }
        .sidebar-header-action h3 { font-size: 1rem; font-weight: 600; }
        .config-list { overflow-y: auto; display: flex; flex-direction: column; gap: 2px; }
        .config-item { display: flex; align-items: center; gap: 8px; padding: 10px; border-radius: 6px; font-size: 0.85rem; color: var(--text-secondary); text-align: left; word-break: break-word; }
        .config-item span { overflow: hidden; text-overflow: ellipsis; }
        .config-item:hover { background: rgba(255,255,255,0.05); }
        .config-item.selected { background: rgba(59, 130, 246, 0.1); color: var(--accent-primary); }
        .config-item:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }

        .editor-main { display: flex; flex-direction: column; overflow: hidden; min-width: 0; }
        .editor-toolbar { display: flex; justify-content: space-between; align-items: center; padding-bottom: 1rem; margin-bottom: 1rem; border-bottom: 1px solid var(--border-color); gap: 1rem; flex-wrap: wrap; }
        .path-display { font-family: monospace; font-size: 0.9rem; color: var(--text-secondary); min-width: 0; overflow: hidden; text-overflow: ellipsis; flex: 1; }
        .path-input { background: var(--bg-tertiary); border: 1px solid var(--border-color); padding: 4px 8px; color: var(--text-primary); border-radius: 4px; width: 100%; min-width: 0; max-width: 300px; }
        .path-input:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }
        .actions { display: flex; align-items: center; gap: 12px; flex-shrink: 0; }
        .status-msg { font-size: 0.8rem; color: var(--text-muted); }
        .danger { color: var(--error); }
        .btn-icon:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }
        .btn:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }

        .visual-config { background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 8px; padding: 1rem; margin-bottom: 1rem; }
        .visual-header { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 0.75rem; }
        .visual-header h4 { font-size: 0.9rem; font-weight: 600; }
        .parse-error { color: var(--error); font-size: 0.75rem; }
        .visual-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1rem; }
        .form-group { display: flex; flex-direction: column; gap: 6px; }
        .form-group label { font-size: 0.8rem; color: var(--text-secondary); }
        .form-group input[type="number"] { background: var(--bg-secondary); border: 1px solid var(--border-color); color: var(--text-primary); border-radius: 6px; padding: 8px 10px; }
        .form-group input[type="number"]:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }
        .form-group.checkbox { align-items: flex-start; }
        .form-group.checkbox input { margin-top: 4px; }
        .form-group.checkbox input:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }
        .hint { font-size: 0.75rem; color: var(--text-muted); }

        .code-editor { flex: 1; background: #0d0d10; border: 1px solid var(--border-color); border-radius: 6px; color: #d1d1d1; padding: 1rem; font-family: 'JetBrains Mono', 'Fira Code', monospace; font-size: 14px; line-height: 1.5; resize: none; min-height: 200px; }
        .code-editor:focus-visible {
          outline: var(--focus-ring-width) solid var(--focus-ring-color);
          outline-offset: var(--focus-ring-offset);
        }
        .empty-state { flex: 1; display: flex; align-items: center; justify-content: center; color: var(--text-muted); }

        @media (max-width: 768px) {
          .config-editor { grid-template-columns: 1fr; height: auto; }
          .editor-sidebar { max-height: 200px; }
          .path-input { max-width: 100%; }
        }
      `}</style>
    </div>
  );
};

export default ConfigEditor;
