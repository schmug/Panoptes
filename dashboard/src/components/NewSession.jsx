import React, { useState, useEffect } from 'react';
import { Play, Settings, FileText, ChevronRight, AlertCircle, ShieldCheck, Server, ChevronDown, Loader, Loader2 } from 'lucide-react';
import * as api from '../api';

/**
 * New session creation form with configuration selection, model options, and session parameters.
 * Loads available configs, models, and API key status from backend.
 * @param {Object} props - Component props
 * @param {Function} props.onStart - Callback invoked with session_id when session is successfully started
 * @returns {JSX.Element} Rendered new session form with config selector and options
 */
const NewSession = ({ onStart }) => {
  const [configs, setConfigs] = useState([]);
  const [selectedConfigPath, setSelectedConfigPath] = useState('');
  const [configContent, setConfigContent] = useState(null);
  const [duration, setDuration] = useState(60);
  const [model, setModel] = useState('');
  const [providerOverrides, setProviderOverrides] = useState({
    supervisor_provider: '',
    subagent_provider: '',
    subagent_model: ''
  });
  const [availableModels, setAvailableModels] = useState([]);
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

  // Ollama state
  const [ollamaStatus, setOllamaStatus] = useState({ available: false, models: [] });
  const [showModelDropdown, setShowModelDropdown] = useState(false);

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
                       settings.api_keys.has_anthropic_key ||
                       settings.api_keys.has_litellm_key ||
                       !!settings.api_keys.litellm_base_url;
        setKeysConfigured(hasKey);

        if (settings.session_defaults) {
          if (settings.session_defaults.duration) {
            setDuration(settings.session_defaults.duration);
          }
          setModel(settings.session_defaults.supervisor_model || '');
          setProviderOverrides({
            supervisor_provider: settings.session_defaults.supervisor_provider || '',
            subagent_provider: settings.session_defaults.subagent_provider || '',
            subagent_model: settings.session_defaults.subagent_model || ''
          });
          setOptions(prev => ({
            ...prev,
            benchmark_mode: settings.session_defaults.benchmark_mode || false,
            skip_todos: settings.session_defaults.skip_todos || false,
            working_hours_start: settings.session_defaults.working_hours_start || 9,
            working_hours_end: settings.session_defaults.working_hours_end || 17,
            working_hours_timezone: settings.session_defaults.working_hours_timezone || 'US/Pacific'
          }));
        }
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

    // Fetch Ollama status for local models
    api.getOllamaStatus()
      .then(setOllamaStatus)
      .catch(err => {
        console.error("Failed to check Ollama status", err);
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

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (showModelDropdown && !event.target.closest('.model-selector-group')) {
        setShowModelDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [showModelDropdown]);

  /**
   * Initiates a new supervisor session with the selected configuration and options.
   * Sends session parameters to the API and invokes onStart callback on success.
   */
  const handleStart = async () => {
    if (!configContent && !resumeId) return;
    setStarting(true);
    try {
      // No longer passing API keys from frontend - backend uses stored settings
      const result = await api.startSession({
        config: configContent || undefined,
        duration,
        model: model || undefined,
        supervisor_provider: providerOverrides.supervisor_provider || undefined,
        subagent_provider: providerOverrides.subagent_provider || undefined,
        subagent_model: providerOverrides.subagent_model || undefined,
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

  /**
   * Renders the API key configuration status indicator.
   * Shows loading, success, or warning state based on keysConfigured state.
   * @returns {JSX.Element} Status indicator with icon and message
   */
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
            <label htmlFor="resume-id-input">Resume Session ID (Optional)</label>
            <input
              id="resume-id-input"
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
                {configs.length === 0 ? (
                    <div className="config-empty-state">
                        <span>No configurations found</span>
                    </div>
                ) : (
                    configs.map(path => (
                    <button
                        key={path}
                        className={`config-item ${selectedConfigPath === path ? 'selected' : ''}`}
                        onClick={() => setSelectedConfigPath(path)}
                    >
                        <span>{path.split('/').pop()}</span>
                        <ChevronRight size={14} />
                    </button>
                    ))
                )}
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
                <label htmlFor="duration-input">Duration (minutes)</label>
                <input
                    id="duration-input"
                    type="number"
                    value={duration}
                    onChange={(e) => setDuration(parseInt(e.target.value))}
                    min="5" max="1440"
                />
                </div>

                <div className="form-group model-selector-group">
                <label htmlFor="model-input">Supervisor Model (Optional)</label>
                <div className="model-selector">
                    <input
                        id="model-input"
                        type="text"
                        placeholder="Select or type model name"
                        value={model}
                        onChange={(e) => setModel(e.target.value)}
                        onFocus={() => setShowModelDropdown(true)}
                    />
                    <button
                        type="button"
                        className="dropdown-toggle"
                        onClick={() => setShowModelDropdown(!showModelDropdown)}
                        aria-label="Toggle model selection dropdown"
                        aria-expanded={showModelDropdown}
                    >
                        <ChevronDown size={16} />
                    </button>
                    {showModelDropdown && (
                        <div className="model-dropdown">
                            {availableModels.length > 0 && (
                                <div className="model-section">
                                    <div className="model-section-header">Cloud Models</div>
                                    {availableModels.map(m => (
                                        <button
                                            key={m.id}
                                            className="model-option"
                                            onClick={() => { setModel(m.id); setShowModelDropdown(false); }}
                                        >
                                            <span className="model-name">{m.name}</span>
                                            <span className="model-provider">{m.provider}</span>
                                        </button>
                                    ))}
                                </div>
                            )}
                            {ollamaStatus.available && ollamaStatus.models.length > 0 && (
                                <div className="model-section">
                                    <div className="model-section-header">
                                        <Server size={14} />
                                        <span>Ollama (Local)</span>
                                    </div>
                                    {ollamaStatus.models.map(m => (
                                        <button
                                            key={m.model}
                                            className="model-option"
                                            onClick={() => { setModel(m.model); setShowModelDropdown(false); }}
                                        >
                                            <span className="model-name">{m.name}</span>
                                            <span className="model-meta">
                                                {m.parameter_size && <span>{m.parameter_size}</span>}
                                                {m.quantization_level && <span className="quant">{m.quantization_level}</span>}
                                            </span>
                                        </button>
                                    ))}
                                </div>
                            )}
                            {!ollamaStatus.available && (
                                <div className="model-section ollama-unavailable">
                                    <div className="model-section-header">
                                        <Server size={14} />
                                        <span>Ollama (Unavailable)</span>
                                    </div>
                                    <div className="ollama-hint">
                                        Start Ollama to use local models
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                </div>
                </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="supervisor-provider-select">Supervisor Provider (Optional)</label>
                <select
                  id="supervisor-provider-select"
                  value={providerOverrides.supervisor_provider}
                  onChange={(e) => setProviderOverrides({ ...providerOverrides, supervisor_provider: e.target.value })}
                >
                  <option value="">Default (Settings)</option>
                  <option value="litellm">LiteLLM</option>
                  <option value="openai">OpenAI</option>
                  <option value="openrouter">OpenRouter</option>
                  <option value="ollama">Ollama</option>
                </select>
                <span className="hint">Overrides the default provider for this session.</span>
              </div>

              <div className="form-group">
                <label htmlFor="subagent-provider-select">Subagent Provider (Optional)</label>
                <select
                  id="subagent-provider-select"
                  value={providerOverrides.subagent_provider}
                  onChange={(e) => setProviderOverrides({ ...providerOverrides, subagent_provider: e.target.value })}
                >
                  <option value="">Match Supervisor</option>
                  <option value="litellm">LiteLLM</option>
                  <option value="openai">OpenAI</option>
                  <option value="openrouter">OpenRouter</option>
                  <option value="ollama">Ollama</option>
                </select>
                <span className="hint">Controls which provider Codex subagents use.</span>
              </div>

              <div className="form-group">
                <label htmlFor="subagent-model-input">Subagent Model (Optional)</label>
                <input
                  id="subagent-model-input"
                  type="text"
                  placeholder="Default (Settings)"
                  value={providerOverrides.subagent_model}
                  onChange={(e) => setProviderOverrides({ ...providerOverrides, subagent_model: e.target.value })}
                />
                <span className="hint">Overrides the subagent model for this session.</span>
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
              {starting ? <Loader2 size={18} className="spin" /> : <Play size={18} />}
              <span aria-live="polite">{starting ? 'Starting...' : (resumeId ? 'Resume Session' : 'Launch Supervisor')}</span>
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
        .config-empty-state { padding: 12px 16px; color: var(--text-muted); font-size: 0.9rem; font-style: italic; background: rgba(255,255,255,0.02); border-radius: 8px; border: 1px dashed var(--border-color); text-align: center; }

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

        /* Model Selector Styles */
        .model-selector-group { position: relative; }
        .model-selector { display: flex; position: relative; }
        .model-selector input { border-radius: 6px 0 0 6px; flex: 1; }
        .model-selector .dropdown-toggle {
          background: var(--bg-tertiary);
          border: 1px solid var(--border-color);
          border-left: none;
          border-radius: 0 6px 6px 0;
          padding: 8px 10px;
          cursor: pointer;
          color: var(--text-secondary);
          display: flex;
          align-items: center;
        }
        .model-selector .dropdown-toggle:hover { background: var(--bg-secondary); }
        .model-dropdown {
          position: absolute;
          top: 100%;
          left: 0;
          right: 0;
          background: var(--bg-secondary);
          border: 1px solid var(--border-color);
          border-radius: 8px;
          margin-top: 4px;
          max-height: 300px;
          overflow-y: auto;
          z-index: 100;
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
        }
        .model-section { padding: 8px 0; }
        .model-section:not(:last-child) { border-bottom: 1px solid var(--border-color); }
        .model-section-header {
          font-size: 0.7rem;
          font-weight: 600;
          color: var(--text-muted);
          text-transform: uppercase;
          padding: 4px 12px;
          display: flex;
          align-items: center;
          gap: 6px;
        }
        .model-option {
          display: flex;
          justify-content: space-between;
          align-items: center;
          width: 100%;
          padding: 8px 12px;
          background: none;
          border: none;
          cursor: pointer;
          color: var(--text-primary);
          font-size: 0.85rem;
          text-align: left;
        }
        .model-option:hover { background: rgba(255, 255, 255, 0.05); }
        .model-name { font-weight: 500; }
        .model-provider { font-size: 0.75rem; color: var(--text-muted); }
        .model-meta { display: flex; gap: 6px; font-size: 0.7rem; color: var(--text-muted); }
        .model-meta .quant { color: var(--accent-primary); }
        .ollama-unavailable { opacity: 0.6; }
        .ollama-hint { font-size: 0.75rem; color: var(--text-muted); padding: 4px 12px 8px; }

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
