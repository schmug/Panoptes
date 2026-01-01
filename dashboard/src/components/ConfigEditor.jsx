import React, { useState, useEffect } from 'react';
import { FileText, Save, Trash2, Plus, RefreshCw, X } from 'lucide-react';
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

        .editor-main { display: flex; flex-direction: column; overflow: hidden; min-width: 0; }
        .editor-toolbar { display: flex; justify-content: space-between; align-items: center; padding-bottom: 1rem; margin-bottom: 1rem; border-bottom: 1px solid var(--border-color); gap: 1rem; flex-wrap: wrap; }
        .path-display { font-family: monospace; font-size: 0.9rem; color: var(--text-secondary); min-width: 0; overflow: hidden; text-overflow: ellipsis; flex: 1; }
        .path-input { background: var(--bg-tertiary); border: 1px solid var(--border-color); padding: 4px 8px; color: var(--text-primary); border-radius: 4px; width: 100%; min-width: 0; max-width: 300px; }
        .actions { display: flex; align-items: center; gap: 12px; flex-shrink: 0; }
        .status-msg { font-size: 0.8rem; color: var(--text-muted); }
        .danger { color: var(--error); }

        .code-editor { flex: 1; background: #0d0d10; border: 1px solid var(--border-color); border-radius: 6px; color: #d1d1d1; padding: 1rem; font-family: 'JetBrains Mono', 'Fira Code', monospace; font-size: 14px; line-height: 1.5; resize: none; outline: none; min-height: 200px; }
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
