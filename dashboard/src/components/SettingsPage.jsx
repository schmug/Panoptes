import React, { useState, useEffect, useCallback } from 'react';
import { Settings, Cpu, Clock, FileText, Save, Loader2, CheckCircle2, AlertCircle, RotateCcw, ChevronRight } from 'lucide-react';
import * as api from '../api';

// Tab definitions
const TABS = [
  { id: 'models', label: 'Models', icon: Cpu },
  { id: 'session', label: 'Session Defaults', icon: Clock },
  { id: 'prompts', label: 'Prompts', icon: FileText },
];

/**
 * Tab component for displaying available AI models.
 * Shows models grouped by provider with availability status.
 * @returns {JSX.Element} The models tab content
 */
const ModelsTab = () => {
  const [models, setModels] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [source, setSource] = useState(null);

  /**
   * Loads available models from LiteLLM or configured providers.
   * @returns {Promise<void>}
   */
  const loadModels = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getLiteLLMModels();
      setModels(data.models || []);
      setSource(data.source);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadModels();
  }, [loadModels]);

  // Group models by provider
  const groupedModels = models.reduce((acc, model) => {
    const provider = model.provider || 'other';
    if (!acc[provider]) acc[provider] = [];
    acc[provider].push(model);
    return acc;
  }, {});

  if (loading) {
    return (
      <div className="loading-state">
        <Loader2 className="spin" size={24} />
        <span>Loading models...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="error-state">
        <AlertCircle size={24} />
        <span>{error}</span>
        <button className="btn btn-secondary" onClick={loadModels}>Retry</button>
      </div>
    );
  }

  return (
    <div className="models-tab">
      <div className="tab-header">
        <h3>Available Models</h3>
        <span className="source-badge">
          Source: {source === 'litellm' ? 'LiteLLM Gateway' : 'Configured Providers'}
        </span>
      </div>

      {Object.entries(groupedModels).map(([provider, providerModels]) => (
        <div key={provider} className="model-group">
          <h4 className="provider-name">{provider}</h4>
          <div className="model-list">
            {providerModels.map(model => (
              <div key={model.id} className="model-item">
                <div className="model-info">
                  <span className="model-name">{model.name}</span>
                  <span className="model-id">{model.id}</span>
                </div>
                <span className={`status-badge ${model.available ? 'available' : 'unavailable'}`}>
                  {model.available ? 'Available' : 'Unavailable'}
                </span>
              </div>
            ))}
          </div>
        </div>
      ))}

      {models.length === 0 && (
        <div className="empty-state">
          <AlertCircle size={24} />
          <p>No models available. Configure API keys in the sidebar to see available models.</p>
        </div>
      )}

      <style jsx>{`
        .models-tab { display: flex; flex-direction: column; gap: 1.5rem; }
        .tab-header { display: flex; justify-content: space-between; align-items: center; }
        .tab-header h3 { font-size: 1.1rem; font-weight: 600; }
        .source-badge { font-size: 0.75rem; color: var(--text-muted); background: var(--bg-tertiary); padding: 4px 8px; border-radius: 4px; }
        .model-group { background: var(--bg-secondary); border-radius: 8px; padding: 1rem; border: 1px solid var(--border-color); }
        .provider-name { font-size: 0.8rem; text-transform: uppercase; color: var(--text-muted); margin-bottom: 0.75rem; font-weight: 600; }
        .model-list { display: flex; flex-direction: column; gap: 8px; }
        .model-item { display: flex; justify-content: space-between; align-items: center; padding: 10px 12px; background: var(--bg-tertiary); border-radius: 6px; }
        .model-info { display: flex; flex-direction: column; gap: 2px; }
        .model-name { font-weight: 500; font-size: 0.9rem; }
        .model-id { font-size: 0.75rem; color: var(--text-muted); font-family: monospace; }
        .status-badge { font-size: 0.7rem; padding: 4px 8px; border-radius: 4px; font-weight: 500; }
        .status-badge.available { background: rgba(16, 185, 129, 0.15); color: var(--success); }
        .status-badge.unavailable { background: rgba(239, 68, 68, 0.15); color: var(--error); }
        .empty-state { display: flex; flex-direction: column; align-items: center; gap: 12px; padding: 2rem; color: var(--text-muted); text-align: center; }
        .loading-state, .error-state { display: flex; align-items: center; gap: 12px; padding: 2rem; justify-content: center; }
        .error-state { flex-direction: column; color: var(--error); }
      `}</style>
    </div>
  );
};

/**
 * Tab component for configuring default session settings.
 * Allows configuration of models, providers, and session parameters.
 * @returns {JSX.Element} The session defaults tab content
 */
const SessionDefaultsTab = () => {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState(null);
  const [formData, setFormData] = useState({
    duration: 60,
    supervisor_provider: '',
    supervisor_model: '',
    subagent_provider: '',
    subagent_model: '',
    summarization_model: '',
    router_model: '',
    benchmark_mode: false,
    skip_todos: false,
    working_hours_start: 9,
    working_hours_end: 17,
    working_hours_timezone: 'US/Pacific'
  });
  const [providerConfig, setProviderConfig] = useState({
    litellm_base_url: '',
    ollama_url: '',
    sec_gemini_base_url: '',
    sec_gemini_websockets_url: '',
    sec_gemini_model: '',
    sec_gemini_enabled: null
  });

  /**
   * Loads session default settings from the backend.
   * @returns {Promise<void>}
   */
  const loadSettings = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.getSettings();
      setFormData({
        duration: data.session_defaults.duration || 60,
        supervisor_provider: data.session_defaults.supervisor_provider || '',
        supervisor_model: data.session_defaults.supervisor_model || '',
        subagent_provider: data.session_defaults.subagent_provider || '',
        subagent_model: data.session_defaults.subagent_model || '',
        summarization_model: data.session_defaults.summarization_model || '',
        router_model: data.session_defaults.router_model || '',
        benchmark_mode: data.session_defaults.benchmark_mode || false,
        skip_todos: data.session_defaults.skip_todos || false,
        working_hours_start: data.session_defaults.working_hours_start || 9,
        working_hours_end: data.session_defaults.working_hours_end || 17,
        working_hours_timezone: data.session_defaults.working_hours_timezone || 'US/Pacific'
      });
      setProviderConfig({
        litellm_base_url: data.api_keys.litellm_base_url || '',
        ollama_url: data.api_keys.ollama_url || '',
        sec_gemini_base_url: data.api_keys.sec_gemini_base_url || '',
        sec_gemini_websockets_url: data.api_keys.sec_gemini_websockets_url || '',
        sec_gemini_model: data.api_keys.sec_gemini_model || '',
        sec_gemini_enabled: data.api_keys.sec_gemini_enabled ?? null
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSettings();
  }, [loadSettings]);

  /**
   * Saves session default settings to the backend.
   * @returns {Promise<void>}
   */
  const handleSave = async () => {
    setSaving(true);
    setSaved(false);
    setError(null);
    try {
      await api.updateSettings({
        session_defaults: formData,
        api_keys: providerConfig
      });
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="loading-state">
        <Loader2 className="spin" size={24} />
        <span>Loading settings...</span>
      </div>
    );
  }

  return (
    <div className="session-tab">
      <div className="tab-header">
        <h3>Session Defaults</h3>
        <p className="tab-description">Configure default settings for new sessions.</p>
      </div>

      {error && (
        <div className="error-banner">
          <AlertCircle size={16} />
          <span>{error}</span>
        </div>
      )}

      <div className="form-section">
        <h4>Basic Settings</h4>
        <div className="form-grid">
          <div className="form-group">
            <label htmlFor="setting-duration">Duration (minutes)</label>
            <input
              id="setting-duration"
              type="number"
              min="5"
              max="1440"
              value={formData.duration}
              onChange={e => setFormData({ ...formData, duration: parseInt(e.target.value) || 60 })}
            />
          </div>
          <div className="form-group">
            <label htmlFor="setting-supervisor-provider">Supervisor Provider</label>
            <select
              id="setting-supervisor-provider"
              value={formData.supervisor_provider}
              onChange={e => setFormData({ ...formData, supervisor_provider: e.target.value })}
            >
              <option value="">Auto</option>
              <option value="litellm">LiteLLM</option>
              <option value="openrouter">OpenRouter</option>
              <option value="openai">OpenAI</option>
              <option value="ollama">Ollama</option>
            </select>
          </div>
          <div className="form-group">
            <label htmlFor="setting-supervisor-model">Supervisor Model</label>
            <input
              id="setting-supervisor-model"
              type="text"
              placeholder="e.g., o4-mini"
              value={formData.supervisor_model}
              onChange={e => setFormData({ ...formData, supervisor_model: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label htmlFor="setting-subagent-provider">Subagent Provider</label>
            <select
              id="setting-subagent-provider"
              value={formData.subagent_provider}
              onChange={e => setFormData({ ...formData, subagent_provider: e.target.value })}
            >
              <option value="">Inherit</option>
              <option value="litellm">LiteLLM</option>
              <option value="openrouter">OpenRouter</option>
              <option value="openai">OpenAI</option>
              <option value="ollama">Ollama</option>
            </select>
          </div>
          <div className="form-group">
            <label htmlFor="setting-subagent-model">Subagent Model</label>
            <input
              id="setting-subagent-model"
              type="text"
              placeholder="e.g., anthropic/claude-sonnet-4"
              value={formData.subagent_model}
              onChange={e => setFormData({ ...formData, subagent_model: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label htmlFor="setting-summarization-model">Summarization Model</label>
            <input
              id="setting-summarization-model"
              type="text"
              placeholder="Inherits from supervisor if empty"
              value={formData.summarization_model}
              onChange={e => setFormData({ ...formData, summarization_model: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label htmlFor="setting-router-model">Router Model</label>
            <input
              id="setting-router-model"
              type="text"
              placeholder="Inherits from supervisor if empty"
              value={formData.router_model}
              onChange={e => setFormData({ ...formData, router_model: e.target.value })}
            />
          </div>
        </div>
      </div>

      <div className="form-section">
        <h4>Provider Settings</h4>
        <div className="form-grid">
          <div className="form-group">
            <label htmlFor="setting-litellm-url">LiteLLM Base URL</label>
            <input
              id="setting-litellm-url"
              type="text"
              placeholder="http://localhost:4000"
              value={providerConfig.litellm_base_url}
              onChange={e => setProviderConfig({ ...providerConfig, litellm_base_url: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label htmlFor="setting-ollama-url">Ollama URL</label>
            <input
              id="setting-ollama-url"
              type="text"
              placeholder="http://localhost:11434"
              value={providerConfig.ollama_url}
              onChange={e => setProviderConfig({ ...providerConfig, ollama_url: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label htmlFor="setting-sec-gemini-enabled">Sec-Gemini Enabled</label>
            <select
              id="setting-sec-gemini-enabled"
              value={
                providerConfig.sec_gemini_enabled === null
                  ? ''
                  : providerConfig.sec_gemini_enabled
                  ? 'true'
                  : 'false'
              }
              onChange={e => {
                const value = e.target.value;
                setProviderConfig({
                  ...providerConfig,
                  sec_gemini_enabled: value === '' ? null : value === 'true'
                });
              }}
            >
              <option value="">Auto</option>
              <option value="true">Enabled</option>
              <option value="false">Disabled</option>
            </select>
          </div>
          <div className="form-group">
            <label htmlFor="setting-sec-gemini-url">Sec-Gemini Base URL</label>
            <input
              id="setting-sec-gemini-url"
              type="text"
              placeholder="https://secgemini.googleapis.com"
              value={providerConfig.sec_gemini_base_url}
              onChange={e => setProviderConfig({ ...providerConfig, sec_gemini_base_url: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label htmlFor="setting-sec-gemini-ws">Sec-Gemini Websockets URL</label>
            <input
              id="setting-sec-gemini-ws"
              type="text"
              placeholder="wss://secgemini.googleapis.com"
              value={providerConfig.sec_gemini_websockets_url}
              onChange={e => setProviderConfig({ ...providerConfig, sec_gemini_websockets_url: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label htmlFor="setting-sec-gemini-model">Sec-Gemini Model</label>
            <input
              id="setting-sec-gemini-model"
              type="text"
              placeholder="sec-gemini-v1"
              value={providerConfig.sec_gemini_model}
              onChange={e => setProviderConfig({ ...providerConfig, sec_gemini_model: e.target.value })}
            />
          </div>
        </div>
      </div>

      <div className="form-section">
        <h4>Default Flags</h4>
        <div className="checkbox-grid">
          <label className="checkbox-item">
            <input
              type="checkbox"
              checked={formData.benchmark_mode}
              onChange={e => setFormData({ ...formData, benchmark_mode: e.target.checked })}
            />
            <span>Benchmark Mode</span>
          </label>
          <label className="checkbox-item">
            <input
              type="checkbox"
              checked={formData.skip_todos}
              onChange={e => setFormData({ ...formData, skip_todos: e.target.checked })}
            />
            <span>Skip Initial TODOs</span>
          </label>
        </div>
      </div>

      <div className="form-section">
        <h4>Working Hours</h4>
        <div className="form-grid">
          <div className="form-group">
            <label htmlFor="setting-work-start">Start Hour (0-23)</label>
            <input
              id="setting-work-start"
              type="number"
              min="0"
              max="23"
              value={formData.working_hours_start}
              onChange={e => setFormData({ ...formData, working_hours_start: parseInt(e.target.value) || 0 })}
            />
          </div>
          <div className="form-group">
            <label htmlFor="setting-work-end">End Hour (0-23)</label>
            <input
              id="setting-work-end"
              type="number"
              min="0"
              max="23"
              value={formData.working_hours_end}
              onChange={e => setFormData({ ...formData, working_hours_end: parseInt(e.target.value) || 0 })}
            />
          </div>
          <div className="form-group">
            <label htmlFor="setting-work-timezone">Timezone</label>
            <input
              id="setting-work-timezone"
              type="text"
              value={formData.working_hours_timezone}
              onChange={e => setFormData({ ...formData, working_hours_timezone: e.target.value })}
            />
          </div>
        </div>
      </div>

      <div className="form-actions">
        <button className="btn btn-primary" onClick={handleSave} disabled={saving}>
          {saving ? (
            <>
              <Loader2 size={16} className="spin" />
              <span>Saving...</span>
            </>
          ) : saved ? (
            <>
              <CheckCircle2 size={16} />
              <span>Saved!</span>
            </>
          ) : (
            <>
              <Save size={16} />
              <span>Save Defaults</span>
            </>
          )}
        </button>
      </div>

      <style jsx>{`
        .session-tab { display: flex; flex-direction: column; gap: 1.5rem; }
        .tab-header h3 { font-size: 1.1rem; font-weight: 600; margin-bottom: 4px; }
        .tab-description { font-size: 0.85rem; color: var(--text-muted); }
        .error-banner { display: flex; align-items: center; gap: 8px; padding: 12px; background: rgba(239, 68, 68, 0.1); border-radius: 8px; color: var(--error); font-size: 0.85rem; }
        .form-section { background: var(--bg-secondary); border-radius: 8px; padding: 1.25rem; border: 1px solid var(--border-color); }
        .form-section h4 { font-size: 0.8rem; text-transform: uppercase; color: var(--text-muted); margin-bottom: 1rem; font-weight: 600; }
        .form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 1rem; }
        .form-group { display: flex; flex-direction: column; gap: 6px; }
        .form-group label { font-size: 0.8rem; font-weight: 500; color: var(--text-secondary); }
        .form-group input { background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 6px; padding: 8px 12px; color: var(--text-primary); font-size: 0.9rem; }
        .form-group select { background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 6px; padding: 8px 12px; color: var(--text-primary); font-size: 0.9rem; }
        .checkbox-grid { display: flex; flex-wrap: wrap; gap: 1rem; }
        .checkbox-item { display: flex; align-items: center; gap: 8px; font-size: 0.85rem; cursor: pointer; color: var(--text-secondary); }
        .checkbox-item input { width: 16px; height: 16px; accent-color: var(--accent-primary); }
        .form-actions { display: flex; justify-content: flex-end; padding-top: 1rem; }
        .loading-state { display: flex; align-items: center; gap: 12px; padding: 2rem; justify-content: center; }
      `}</style>
    </div>
  );
};

/**
 * Tab component for viewing and editing system prompts.
 * Allows customization of prompts with variable interpolation.
 * @returns {JSX.Element} The prompts tab content
 */
const PromptsTab = () => {
  const [prompts, setPrompts] = useState([]);
  const [selectedPrompt, setSelectedPrompt] = useState(null);
  const [promptContent, setPromptContent] = useState(null);
  const [editContent, setEditContent] = useState('');
  const [loading, setLoading] = useState(true);
  const [loadingPrompt, setLoadingPrompt] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState(null);

  /**
   * Loads the list of available prompts.
   * @returns {Promise<void>}
   */
  const loadPrompts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listPrompts();
      setPrompts(data);
      // Select first prompt by default
      if (data.length > 0 && !selectedPrompt) {
        setSelectedPrompt(data[0].id);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [selectedPrompt]);

  /**
   * Loads the content of a specific prompt.
   * @param {string} promptId - The ID of the prompt to load
   * @returns {Promise<void>}
   */
  const loadPromptContent = useCallback(async (promptId) => {
    setLoadingPrompt(true);
    setError(null);
    try {
      const data = await api.getPrompt(promptId);
      setPromptContent(data);
      setEditContent(data.content);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingPrompt(false);
    }
  }, []);

  useEffect(() => {
    loadPrompts();
  }, [loadPrompts]);

  useEffect(() => {
    if (selectedPrompt) {
      loadPromptContent(selectedPrompt);
    }
  }, [selectedPrompt, loadPromptContent]);

  /**
   * Saves the edited prompt content to the backend.
   * @returns {Promise<void>}
   */
  const handleSave = async () => {
    if (!selectedPrompt) return;
    setSaving(true);
    setSaved(false);
    setError(null);
    try {
      const updated = await api.updatePrompt(selectedPrompt, editContent);
      setPromptContent(updated);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
      // Refresh prompts list to update has_custom status
      loadPrompts();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  /**
   * Resets the selected prompt to its default content.
   * Prompts user for confirmation before resetting.
   * @returns {Promise<void>}
   */
  const handleReset = async () => {
    if (!selectedPrompt) return;
    if (!confirm('Reset this prompt to its default content? Your custom changes will be lost.')) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await api.resetPrompt(selectedPrompt);
      setPromptContent(updated);
      setEditContent(updated.content);
      loadPrompts();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const hasChanges = promptContent && editContent !== promptContent.content;

  // Group prompts by category
  const groupedPrompts = prompts.reduce((acc, p) => {
    if (!acc[p.category]) acc[p.category] = [];
    acc[p.category].push(p);
    return acc;
  }, {});

  if (loading) {
    return (
      <div className="loading-state">
        <Loader2 className="spin" size={24} />
        <span>Loading prompts...</span>
      </div>
    );
  }

  return (
    <div className="prompts-tab">
      <div className="prompts-sidebar">
        <div className="sidebar-header">
          <h4>Prompts</h4>
        </div>
        {Object.entries(groupedPrompts).map(([category, categoryPrompts]) => (
          <div key={category} className="prompt-category">
            <span className="category-label">{category}</span>
            {categoryPrompts.map(prompt => (
              <button
                key={prompt.id}
                className={`prompt-item ${selectedPrompt === prompt.id ? 'selected' : ''}`}
                onClick={() => setSelectedPrompt(prompt.id)}
              >
                <span className="prompt-name">{prompt.name}</span>
                {prompt.has_custom && <span className="custom-badge">Custom</span>}
                <ChevronRight size={14} />
              </button>
            ))}
          </div>
        ))}
      </div>

      <div className="prompts-editor">
        {loadingPrompt ? (
          <div className="loading-state">
            <Loader2 className="spin" size={24} />
            <span>Loading prompt...</span>
          </div>
        ) : promptContent ? (
          <>
            <div className="editor-header">
              <div className="prompt-meta">
                <h3>{promptContent.name}</h3>
                <p className="prompt-description">{promptContent.description}</p>
                {promptContent.variables.length > 0 && (
                  <div className="variables-list">
                    <span className="variables-label">Variables:</span>
                    {promptContent.variables.map(v => (
                      <code key={v} className="variable-tag">{`{${v}}`}</code>
                    ))}
                  </div>
                )}
              </div>
              <div className="editor-actions">
                {promptContent.is_custom && (
                  <button className="btn btn-secondary" onClick={handleReset} disabled={saving}>
                    <RotateCcw size={14} />
                    <span>Reset</span>
                  </button>
                )}
                <button
                  className="btn btn-primary"
                  onClick={handleSave}
                  disabled={saving || !hasChanges}
                >
                  {saving ? (
                    <>
                      <Loader2 size={14} className="spin" />
                      <span>Saving...</span>
                    </>
                  ) : saved ? (
                    <>
                      <CheckCircle2 size={14} />
                      <span>Saved!</span>
                    </>
                  ) : (
                    <>
                      <Save size={14} />
                      <span>Save</span>
                    </>
                  )}
                </button>
              </div>
            </div>

            {error && (
              <div className="error-banner">
                <AlertCircle size={16} />
                <span>{error}</span>
              </div>
            )}

            <textarea
              className="prompt-textarea"
              value={editContent}
              onChange={e => setEditContent(e.target.value)}
              spellCheck={false}
            />

            {promptContent.is_custom && promptContent.default_content && (
              <details className="default-content">
                <summary>View Default Content</summary>
                <pre>{promptContent.default_content}</pre>
              </details>
            )}
          </>
        ) : (
          <div className="empty-state">
            <FileText size={32} />
            <p>Select a prompt to edit</p>
          </div>
        )}
      </div>

      <style jsx>{`
        .prompts-tab { display: grid; grid-template-columns: 280px 1fr; gap: 1.5rem; min-height: 500px; }
        .prompts-sidebar { background: var(--bg-secondary); border-radius: 8px; padding: 1rem; border: 1px solid var(--border-color); overflow-y: auto; max-height: 600px; }
        .sidebar-header h4 { font-size: 0.9rem; font-weight: 600; margin-bottom: 1rem; }
        .prompt-category { margin-bottom: 1rem; }
        .category-label { font-size: 0.7rem; text-transform: uppercase; color: var(--text-muted); font-weight: 700; display: block; margin-bottom: 6px; padding-left: 8px; }
        .prompt-item { display: flex; align-items: center; gap: 8px; width: 100%; padding: 10px 12px; border-radius: 6px; font-size: 0.85rem; color: var(--text-secondary); background: none; border: none; cursor: pointer; text-align: left; transition: all 0.15s ease; }
        .prompt-item:hover { background: rgba(255, 255, 255, 0.05); }
        .prompt-item.selected { background: rgba(59, 130, 246, 0.1); color: var(--accent-primary); }
        .prompt-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .custom-badge { font-size: 0.65rem; padding: 2px 6px; border-radius: 4px; background: rgba(59, 130, 246, 0.15); color: var(--accent-primary); font-weight: 500; }

        .prompts-editor { background: var(--bg-secondary); border-radius: 8px; padding: 1.25rem; border: 1px solid var(--border-color); display: flex; flex-direction: column; gap: 1rem; }
        .editor-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; flex-wrap: wrap; }
        .prompt-meta h3 { font-size: 1rem; font-weight: 600; margin-bottom: 4px; }
        .prompt-description { font-size: 0.85rem; color: var(--text-muted); }
        .variables-list { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; align-items: center; }
        .variables-label { font-size: 0.75rem; color: var(--text-muted); }
        .variable-tag { font-size: 0.75rem; padding: 2px 6px; border-radius: 4px; background: var(--bg-tertiary); color: var(--accent-primary); }
        .editor-actions { display: flex; gap: 8px; flex-shrink: 0; }

        .error-banner { display: flex; align-items: center; gap: 8px; padding: 12px; background: rgba(239, 68, 68, 0.1); border-radius: 8px; color: var(--error); font-size: 0.85rem; }

        .prompt-textarea { flex: 1; min-height: 300px; background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 8px; padding: 1rem; color: var(--text-primary); font-family: 'JetBrains Mono', 'Fira Code', monospace; font-size: 0.85rem; line-height: 1.6; resize: vertical; }
        .prompt-textarea:focus { outline: none; border-color: var(--accent-primary); }

        .default-content { margin-top: 1rem; }
        .default-content summary { cursor: pointer; font-size: 0.8rem; color: var(--text-muted); padding: 8px 0; }
        .default-content pre { margin-top: 8px; padding: 1rem; background: var(--bg-tertiary); border-radius: 8px; font-size: 0.8rem; overflow-x: auto; max-height: 200px; overflow-y: auto; color: var(--text-secondary); white-space: pre-wrap; }

        .empty-state { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; color: var(--text-muted); gap: 12px; }
        .loading-state { display: flex; align-items: center; gap: 12px; padding: 2rem; justify-content: center; }

        @media (max-width: 900px) {
          .prompts-tab { grid-template-columns: 1fr; }
          .prompts-sidebar { max-height: 250px; }
        }
      `}</style>
    </div>
  );
};

/**
 * Main settings page component.
 * Provides tabbed interface for models, session defaults, and prompts configuration.
 * @returns {JSX.Element} The settings page component
 */
const SettingsPage = () => {
  const [activeTab, setActiveTab] = useState('models');

  return (
    <div className="settings-page">
      <div className="settings-header">
        <Settings size={24} className="accent" />
        <h2>Settings</h2>
      </div>

      <div className="tabs-container">
        <div className="tabs-nav">
          {TABS.map(tab => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                className={`tab-btn ${activeTab === tab.id ? 'active' : ''}`}
                onClick={() => setActiveTab(tab.id)}
              >
                <Icon size={16} />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>

        <div className="tab-content">
          {activeTab === 'models' && <ModelsTab />}
          {activeTab === 'session' && <SessionDefaultsTab />}
          {activeTab === 'prompts' && <PromptsTab />}
        </div>
      </div>

      <style jsx>{`
        .settings-page { max-width: 1200px; margin: 0 auto; }
        .settings-header { display: flex; align-items: center; gap: 12px; margin-bottom: 1.5rem; }
        .settings-header h2 { font-size: 1.25rem; font-weight: 700; }
        .accent { color: var(--accent-primary); }

        .tabs-container { background: var(--bg-secondary); border-radius: 12px; border: 1px solid var(--border-color); overflow: hidden; }
        .tabs-nav { display: flex; border-bottom: 1px solid var(--border-color); background: var(--bg-tertiary); }
        .tab-btn { display: flex; align-items: center; gap: 8px; padding: 1rem 1.5rem; font-size: 0.9rem; font-weight: 500; color: var(--text-secondary); background: none; border: none; cursor: pointer; transition: all 0.15s ease; border-bottom: 2px solid transparent; margin-bottom: -1px; }
        .tab-btn:hover { color: var(--text-primary); background: rgba(255, 255, 255, 0.03); }
        .tab-btn.active { color: var(--accent-primary); border-bottom-color: var(--accent-primary); background: var(--bg-secondary); }

        .tab-content { padding: 1.5rem; }

        .spin { animation: spin 1s linear infinite; }
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }

        @media (max-width: 600px) {
          .tabs-nav { overflow-x: auto; }
          .tab-btn { padding: 0.75rem 1rem; white-space: nowrap; }
          .tab-btn span { display: none; }
        }
      `}</style>
    </div>
  );
};

export default SettingsPage;
