import React, { useState, useEffect } from 'react';
import { Play, Settings, FileText, ChevronRight, AlertCircle, ShieldCheck, Loader, ChevronDown } from 'lucide-react';
import * as api from '../api';

const NewSession = ({ onStart }) => {
  const [configs, setConfigs] = useState([]);
  const [selectedConfigPath, setSelectedConfigPath] = useState('');
  const [configContent, setConfigContent] = useState(null);
  const [duration, setDuration] = useState(60);
  const [model, setModel] = useState('');
  const [availableModels, setAvailableModels] = useState([]);
  const [showModelInput, setShowModelInput] = useState(false);
  const [resumeId, setResumeId] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [configError, setConfigError] = useState(null);
  const [options, setOptions] = useState({
    skip_todos: false,
    benchmark_mode: false,
    use_prompt_generation: false,
    verbose: false,
    finish_on_submit: false,
    // codex_binary is not set here - server uses CODEX_BINARY env var
    working_hours_start: 9,
    working_hours_end: 17,
    working_hours_timezone: 'US/Pacific'
  });
  const [starting, setStarting] = useState(false);
  const [keysConfigured, setKeysConfigured] = useState(null); // null = loading

  useEffect(() => {
    api.listConfigs()
      .then(setConfigs)
      .catch(err => {
        console.error("Failed to load configs", err);
        setConfigError("Failed to load configurations");
      });

    // Check if API keys are configured in backend settings
    api.getSettings()
      .then(settings => {
        const hasKey = settings.api_keys.has_openai_key ||
                       settings.api_keys.has_openrouter_key ||
                       settings.api_keys.has_anthropic_key;
        setKeysConfigured(hasKey);
      })
      .catch(err => {
        console.error("Failed to load settings", err);
        setKeysConfigured(false);
      });

    // Load available models from LiteLLM
    api.getLiteLLMModels()
      .then(data => {
        setAvailableModels(data.models || []);
      })
      .catch(err => {
        console.error("Failed to load models", err);
        // Silently fail - user can still enter model manually
      });
  }, []);

  useEffect(() => {
    if (selectedConfigPath) {
      setConfigError(null);
      api.getConfig(selectedConfigPath)
        .then(setConfigContent)
        .catch(err => {
          console.error("Failed to load config content", err);
          setConfigError(`Failed to load config: ${err.message}`);
          setConfigContent(null);
        });
    }
  }, [selectedConfigPath]);

  const handleStart = async () => {
    if (!configContent && !resumeId) return;
    setStarting(true);
    try {
      // No longer passing API keys from frontend - backend uses stored settings
      const result = await api.startSession({
        config: configContent || undefined,
        duration,
        model: model || undefined,
        resume_id: resumeId || undefined,
        ...options
      });
      if (result.session_id) {
        onStart(result.session_id);
      }
    } catch (err) {
      console.error("Failed to start session", err);
      alert(`Failed to start session: ${err.message}`);
    } finally {
      setStarting(false);
    }
  };

  const renderKeyStatus = () => {
    if (keysConfigured === null) {
      return (
        <div style={{ color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '4px' }}>
          <Loader size={14} className="spin" />
          <span>Checking API keys...</span>
        </div>
      );
    }

    if (keysConfigured) {
      return (
        <div style={{ color: 'var(--success)', display: 'flex', alignItems: 'center', gap: '4px' }}>
          <ShieldCheck size={14} />
          <span>API Keys Configured</span>
        </div>
      );
    }

    return (
      <div style={{ color: 'var(--warning)', display: 'flex', alignItems: 'center', gap: '4px' }}>
        <AlertCircle size={14} />
        <span>API Keys Missing - Configure in Sidebar</span>
      </div>
    );
  };

  return (
    <div className="new-session">
      <div className="setup-grid">
        <div className="config-selector card">
          <div className="section-header">
            <FileText size={18} />
            <h3>Configuration</h3>
          </div>

          <div className="form-group" style={{ marginBottom: '1.5rem' }}>
            <label htmlFor="resume-session-id">Resume Session ID (Optional)</label>
            <input
              id="resume-session-id"
              type="text"
              placeholder="e.g. session_12345678"
              value={resumeId}
              onChange={(e) => setResumeId(e.target.value)}
            />
            <span className="hint">Overrides selected config</span>
          </div>

          {configError && (
            <div className="config-error" style={{
              color: 'var(--error)',
              padding: '12px',
              marginBottom: '1rem',
              background: 'rgba(239, 68, 68, 0.1)',
              borderRadius: '8px',
              display: 'flex',
              alignItems: 'center',
              gap: '8px'
            }}>
              <AlertCircle size={16} />
              <span>{configError}</span>
            </div>
          )}

          {!resumeId && (
            <div className="config-list">
                <span className="section-label">Or Select New:</span>
                {configs.map(path => (
                <button
                    key={path}
                    className={`config-item ${selectedConfigPath === path ? 'selected' : ''}`}
                    onClick={() => setSelectedConfigPath(path)}
                >
                    <span>{path.split('/').pop()}</span>
                    <ChevronRight size={14} />
                </button>
                ))}
            </div>
          )}
        </div>

        <div className="options-panel">
          <div className="card">
            <div className="section-header">
              <Settings size={18} />
              <h3>Session Options</h3>
            </div>

            <div className="form-row">
                <div className="form-group">
                <label htmlFor="session-duration">Duration (minutes)</label>
                <input
                    id="session-duration"
                    type="number"
                    value={duration}
                    onChange={(e) => setDuration(parseInt(e.target.value))}
                    min="5" max="1440"
                />
                </div>

                <div className="form-group">
                <label htmlFor="supervisor-model">Supervisor Model (Optional)</label>
                {availableModels.length > 0 && !showModelInput ? (
                  <div className="model-select-wrapper">
                    <select
                      id="supervisor-model"
                      value={model}
                      onChange={(e) => {
                        if (e.target.value === '__custom__') {
                          setShowModelInput(true);
                          setModel('');
                        } else {
                          setModel(e.target.value);
                        }
                      }}
                    >
                      <option value="">Use Default</option>
                      {availableModels.map(m => (
                        <option key={m.id} value={m.id}>
                          {m.name} ({m.provider})
                        </option>
                      ))}
                      <option value="__custom__">Enter Custom...</option>
                    </select>
                    <ChevronDown size={16} className="select-icon" />
                  </div>
                ) : (
                  <div className="model-input-wrapper">
                    <input
                      id="supervisor-model"
                      type="text"
                      placeholder="e.g. o4-mini"
                      value={model}
                      onChange={(e) => setModel(e.target.value)}
                    />
                    {availableModels.length > 0 && (
                      <button
                        type="button"
                        className="btn-text select-toggle"
                        onClick={() => { setShowModelInput(false); setModel(''); }}
                      >
                        Select from list
                      </button>
                    )}
                  </div>
                )}
                </div>
            </div>

            <div className="checkbox-group">
              <label className="checkbox-item">
                <input
                  type="checkbox"
                  checked={options.benchmark_mode}
                  onChange={(e) => setOptions({...options, benchmark_mode: e.target.checked})}
                />
                <span>Benchmark Mode</span>
              </label>
              <label className="checkbox-item">
                <input
                  type="checkbox"
                  checked={options.use_prompt_generation}
                  onChange={(e) => setOptions({...options, use_prompt_generation: e.target.checked})}
                />
                <span>Prompt Generation</span>
              </label>
              <label className="checkbox-item">
                <input
                  type="checkbox"
                  checked={options.skip_todos}
                  onChange={(e) => setOptions({...options, skip_todos: e.target.checked})}
                />
                <span>Skip Initial TODOs</span>
              </label>
            </div>

            <div className="key-status" style={{ marginBottom: '1.5rem', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '8px' }}>
                {renderKeyStatus()}
            </div>

            <button
                className="btn-text advanced-toggle"
                onClick={() => setShowAdvanced(!showAdvanced)}
                style={{ marginBottom: '1rem', color: 'var(--accent-primary)', fontSize: '0.8rem' }}
            >
                {showAdvanced ? 'Hide Advanced Options' : 'Show Advanced Options'}
            </button>

            {showAdvanced && (
                <div className="advanced-options glass">
                    <div className="form-row">
                        <div className="checkbox-item">
                            <input
                                type="checkbox"
                                checked={options.verbose}
                                onChange={(e) => setOptions({...options, verbose: e.target.checked})}
                            />
                            <span>Verbose Logging</span>
                        </div>
                        <div className="checkbox-item" style={{ marginTop: '24px' }}>
                            <input
                                type="checkbox"
                                checked={options.finish_on_submit}
                                onChange={(e) => setOptions({...options, finish_on_submit: e.target.checked})}
                            />
                            <span>Finish on Submit</span>
                        </div>
                    </div>

                    <div className="form-header">Working Hours</div>
                    <div className="form-row">
                        <div className="form-group">
                            <label htmlFor="work-start-hour">Start Hour (0-23)</label>
                            <input
                                id="work-start-hour"
                                type="number"
                                value={options.working_hours_start}
                                onChange={(e) => setOptions({...options, working_hours_start: parseInt(e.target.value)})}
                                min="0" max="23"
                            />
                        </div>
                        <div className="form-group">
                            <label htmlFor="work-end-hour">End Hour (0-23)</label>
                            <input
                                id="work-end-hour"
                                type="number"
                                value={options.working_hours_end}
                                onChange={(e) => setOptions({...options, working_hours_end: parseInt(e.target.value)})}
                                min="0" max="23"
                            />
                        </div>
                        <div className="form-group">
                            <label htmlFor="work-timezone">Timezone</label>
                            <input
                                id="work-timezone"
                                type="text"
                                value={options.working_hours_timezone}
                                onChange={(e) => setOptions({...options, working_hours_timezone: e.target.value})}
                            />
                        </div>
                    </div>
                </div>
            )}

            <button
              className="btn btn-primary start-btn"
              disabled={(!configContent && !resumeId) || starting}
              onClick={handleStart}
            >
              <Play size={18} />
              <span>{starting ? 'Starting...' : (resumeId ? 'Resume Session' : 'Launch Supervisor')}</span>
            </button>
          </div>

          {configContent && !resumeId && (
            <div className="config-preview card glass">
               <div className="preview-header">Configuration Preview</div>
               <pre>{JSON.stringify(configContent, null, 2)}</pre>
            </div>
          )}
        </div>
      </div>

      <style jsx>{`
        .new-session { max-width: 1000px; margin: 0 auto; }
        .setup-grid { display: grid; grid-template-columns: 320px 1fr; gap: 2rem; }
        .section-header { display: flex; align-items: center; gap: 10px; margin-bottom: 1.5rem; }
        .config-list { display: flex; flex-direction: column; gap: 4px; }
        .config-item { display: flex; justify-content: space-between; align-items: center; padding: 12px 16px; border-radius: 8px; font-size: 0.9rem; color: var(--text-secondary); border: 1px solid transparent; text-align: left; background: none; cursor: pointer; word-break: break-word; }
        .config-item:hover { background: rgba(255,255,255,0.05); }
        .config-item.selected { background: rgba(59, 130, 246, 0.1); border-color: var(--accent-primary); color: var(--accent-primary); }
        .section-label { font-size: 0.75rem; color: var(--text-muted); margin-bottom: 8px; font-weight: 600; text-transform: uppercase; }

        .options-panel { display: flex; flex-direction: column; gap: 1.5rem; min-width: 0; }
        .form-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 1rem; margin-bottom: 1rem; }
        .form-group { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
        .form-group label { font-size: 0.8rem; font-weight: 600; color: var(--text-secondary); }
        .form-group input { background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 6px; padding: 8px 12px; color: var(--text-primary); font-size: 0.9rem; width: 100%; min-width: 0; }
        .form-group select { background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 6px; padding: 8px 12px; color: var(--text-primary); font-size: 0.9rem; width: 100%; min-width: 0; appearance: none; cursor: pointer; }
        .model-select-wrapper { position: relative; }
        .model-select-wrapper .select-icon { position: absolute; right: 12px; top: 50%; transform: translateY(-50%); color: var(--text-muted); pointer-events: none; }
        .model-input-wrapper { display: flex; flex-direction: column; gap: 4px; }
        .select-toggle { font-size: 0.75rem; color: var(--accent-primary); text-align: left; }
        .select-toggle:hover { text-decoration: underline; }
        .hint { font-size: 0.7rem; color: var(--text-muted); margin-top: 2px; }

        .checkbox-group { display: flex; flex-direction: column; gap: 12px; margin-bottom: 1.5rem; }
        .checkbox-item { display: flex; align-items: center; gap: 10px; font-size: 0.85rem; cursor: pointer; color: var(--text-secondary); }
        .checkbox-item input { width: 16px; height: 16px; accent-color: var(--accent-primary); flex-shrink: 0; }

        .advanced-options { padding: 1.5rem; border-radius: 8px; margin-bottom: 1.5rem; border: 1px solid var(--border-color); }
        .form-header { font-size: 0.8rem; font-weight: 700; color: var(--text-muted); margin: 1rem 0 0.5rem; text-transform: uppercase; }

        .start-btn { width: 100%; justify-content: center; padding: 0.75rem; font-size: 1rem; margin-top: 1rem; }
        .config-preview { font-family: monospace; font-size: 0.8rem; max-height: 300px; overflow-y: auto; overflow-x: auto; padding: 1rem; border: 1px solid var(--border-color); }
        .config-preview pre { margin: 0; white-space: pre-wrap; word-break: break-word; }
        .preview-header { font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.1em; color: var(--text-muted); margin-bottom: 10px; font-weight: 700; }
        .btn-text { background: none; border: none; cursor: pointer; padding: 0; }

        .spin { animation: spin 1s linear infinite; }
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }

        @media (max-width: 768px) {
          .setup-grid { grid-template-columns: 1fr; }
          .form-row { grid-template-columns: 1fr; }
        }
      `}</style>
    </div>
  );
};

export default NewSession;
