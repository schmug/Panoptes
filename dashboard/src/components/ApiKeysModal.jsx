import React, { useState, useEffect, useCallback } from 'react';
import { X, Key, ShieldCheck, AlertTriangle, CheckCircle, Loader, RefreshCw, Eye, EyeOff } from 'lucide-react';
import * as api from '../api';

/**
 * Modal component for managing API keys configuration.
 * Allows users to add, test, and delete API keys for various providers.
 * @param {Object} props - Component props
 * @param {boolean} props.isOpen - Whether the modal is currently open
 * @param {Function} props.onClose - Callback to close the modal
 * @returns {JSX.Element|null} The modal component or null if not open
 */
const ApiKeysModal = ({ isOpen, onClose }) => {
  const [keys, setKeys] = useState({
    openai_key: '',
    openrouter_key: '',
    anthropic_key: '',
    litellm_key: '',
    sec_gemini_key: ''
  });
  const [serverStatus, setServerStatus] = useState({
    has_openai_key: false,
    has_openrouter_key: false,
    has_anthropic_key: false,
    has_litellm_key: false,
    has_sec_gemini_key: false,
    openai_key_masked: null,
    openrouter_key_masked: null,
    anthropic_key_masked: null,
    litellm_key_masked: null,
    sec_gemini_key_masked: null
  });
  const [testResults, setTestResults] = useState({});
  const [testing, setTesting] = useState({});
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Visibility state for each key field
  const [showPassword, setShowPassword] = useState({
    openrouter: false,
    openai: false,
    litellm: false,
    anthropic: false,
    sec_gemini: false
  });

  /**
   * Loads API key settings from the backend.
   * Fetches current key status and masked key values when modal opens.
   * @returns {Promise<void>}
   */
  const loadSettings = useCallback(async () => {
    if (!isOpen) return;

    setLoading(true);
    setError(null);
    try {
      const settings = await api.getSettings();
      setServerStatus({
        has_openai_key: settings.api_keys.has_openai_key,
        has_openrouter_key: settings.api_keys.has_openrouter_key,
        has_anthropic_key: settings.api_keys.has_anthropic_key,
        has_litellm_key: settings.api_keys.has_litellm_key,
        has_sec_gemini_key: settings.api_keys.has_sec_gemini_key,
        openai_key_masked: settings.api_keys.openai_key,
        openrouter_key_masked: settings.api_keys.openrouter_key,
        anthropic_key_masked: settings.api_keys.anthropic_key,
        litellm_key_masked: settings.api_keys.litellm_key,
        sec_gemini_key_masked: settings.api_keys.sec_gemini_key
      });
      // Reset input fields (user needs to enter new keys to update)
      setKeys({
        openai_key: '',
        openrouter_key: '',
        anthropic_key: '',
        litellm_key: '',
        sec_gemini_key: ''
      });
      setTestResults({});
      // Reset visibility
      setShowPassword({
        openrouter: false,
        openai: false,
        litellm: false,
        anthropic: false,
        sec_gemini: false
      });
    } catch (err) {
      console.error('Failed to load settings:', err);
      setError('Failed to load settings from server');
    } finally {
      setLoading(false);
    }
  }, [isOpen]);

  useEffect(() => {
    loadSettings();
  }, [loadSettings]);

  // Close modal on Escape key press
  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [onClose]);

  /**
   * Tests an API key with the specified provider.
   * Validates the key by making a test API call.
   * @param {string} provider - The provider name (e.g., 'openai', 'openrouter')
   * @param {string} key - The API key to test
   * @returns {Promise<void>}
   */
  const handleTestKey = async (provider, key) => {
    if (!key || !key.trim()) return;

    setTesting(prev => ({ ...prev, [provider]: true }));
    setTestResults(prev => ({ ...prev, [provider]: null }));

    try {
      const result = await api.testApiKey(provider, key);
      setTestResults(prev => ({ ...prev, [provider]: result }));
    } catch (err) {
      setTestResults(prev => ({
        ...prev,
        [provider]: { valid: false, error: err.message }
      }));
    } finally {
      setTesting(prev => ({ ...prev, [provider]: false }));
    }
  };

  /**
   * Saves API keys to the backend.
   * Only sends non-empty keys for update.
   * @returns {Promise<void>}
   */
  const handleSave = async () => {
    setSaving(true);
    setError(null);

    try {
      // Build update object with only non-empty keys
      const apiKeysUpdate = {};
      if (keys.openai_key.trim()) {
        apiKeysUpdate.openai_key = keys.openai_key.trim();
      }
      if (keys.openrouter_key.trim()) {
        apiKeysUpdate.openrouter_key = keys.openrouter_key.trim();
      }
      if (keys.anthropic_key.trim()) {
        apiKeysUpdate.anthropic_key = keys.anthropic_key.trim();
      }
      if (keys.litellm_key.trim()) {
        apiKeysUpdate.litellm_key = keys.litellm_key.trim();
      }
      if (keys.sec_gemini_key.trim()) {
        apiKeysUpdate.sec_gemini_key = keys.sec_gemini_key.trim();
      }

      // Only update if there are changes
      if (Object.keys(apiKeysUpdate).length > 0) {
        await api.updateSettings({ api_keys: apiKeysUpdate });
      }

      setSaved(true);
      setTimeout(() => {
        setSaved(false);
        onClose();
      }, 1500);
    } catch (err) {
      console.error('Failed to save settings:', err);
      setError(`Failed to save: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  /**
   * Deletes an API key for the specified provider.
   * Refreshes settings after successful deletion.
   * @param {string} provider - The provider name to delete the key for
   * @returns {Promise<void>}
   */
  const handleDeleteKey = async (provider) => {
    try {
      await api.deleteApiKey(provider);
      await loadSettings();
    } catch (err) {
      console.error('Failed to delete key:', err);
      setError(`Failed to delete: ${err.message}`);
    }
  };

  /**
   * Toggles the visibility of the password field for a provider.
   * @param {string} provider - The provider name
   */
  const toggleVisibility = (provider) => {
    setShowPassword(prev => ({ ...prev, [provider]: !prev[provider] }));
  };

  /**
   * Renders the status indicator for a configured API key.
   * Shows masked key value and delete button.
   * @param {string} provider - The provider name
   * @param {boolean} hasKey - Whether a key is configured for this provider
   * @param {string} maskedKey - The masked key value to display
   * @returns {JSX.Element|null} Status display element or null if no key configured
   */
  const renderKeyStatus = (provider, hasKey, maskedKey) => {
    if (!hasKey) return null;

    return (
      <div className="key-status configured">
        <CheckCircle size={14} />
        <span>Configured: {maskedKey}</span>
        <button
          className="delete-key-btn"
          onClick={() => handleDeleteKey(provider)}
          title="Remove this key"
          aria-label={`Remove configured ${provider} key`}
        >
          <X size={12} />
        </button>
      </div>
    );
  };

  /**
   * Renders a test button for an API key.
   * Shows different states: test, testing, valid, or invalid.
   * @param {string} provider - The provider name
   * @param {string} key - The API key value
   * @param {boolean} [supportsTest=true] - Whether this provider supports key testing
   * @returns {JSX.Element|null} Test button element or null if testing not supported
   */
  const renderTestButton = (provider, key, supportsTest = true) => {
    if (!supportsTest) return null;
    const result = testResults[provider];
    const isTesting = testing[provider];

    if (isTesting) {
      return (
        <button
          className="test-btn testing"
          disabled
          aria-label={`Testing ${provider} key...`}
        >
          <Loader size={14} className="spin" />
        </button>
      );
    }

    if (result) {
      if (result.valid) {
        return (
          <button
            className="test-btn valid"
            disabled
            aria-label={`${provider} key is valid`}
          >
            <CheckCircle size={14} />
          </button>
        );
      } else {
        return (
          <button
            className="test-btn invalid"
            onClick={() => handleTestKey(provider, key)}
            title={result.error}
            aria-label={`${provider} key invalid: ${result.error}`}
          >
            <AlertTriangle size={14} />
          </button>
        );
      }
    }

    return (
      <button
        className="test-btn"
        onClick={() => handleTestKey(provider, key)}
        disabled={!key || !key.trim()}
        aria-label={`Test ${provider} key`}
      >
        Test
      </button>
    );
  };

  /**
   * Renders a password input with visibility toggle and test button.
   * @param {string} provider - The provider identifier
   * @param {string} label - The label for the input
   * @param {string} value - The input value
   * @param {Function} onChange - Change handler
   * @param {string} placeholder - Placeholder text
   * @param {boolean} [supportsTest=true] - Whether to show test button
   * @param {string} [hint] - Optional hint text to display below the input
   * @returns {JSX.Element} The rendered input group
   */
  const renderInputGroup = (provider, label, value, onChange, placeholder, supportsTest = true, hint = null) => (
    <div className="form-group">
      <label htmlFor={`key-${provider}`}>{label}</label>
      {renderKeyStatus(provider, serverStatus[`has_${provider}_key`], serverStatus[`${provider}_key_masked`])}
      <div className="input-with-button">
        <div className="password-wrapper">
          <input
            id={`key-${provider}`}
            type={showPassword[provider] ? "text" : "password"}
            placeholder={placeholder}
            value={value}
            onChange={onChange}
          />
          <button
            className="visibility-toggle"
            onClick={() => toggleVisibility(provider)}
            aria-label={showPassword[provider] ? `Hide ${label}` : `Show ${label}`}
            type="button"
          >
            {showPassword[provider] ? <EyeOff size={14} /> : <Eye size={14} />}
          </button>
        </div>
        {renderTestButton(provider, value, supportsTest)}
      </div>
      {hint && <span className="hint">{hint}</span>}
    </div>
  );

  if (!isOpen) return null;

  const hasAnyKey =
    serverStatus.has_openai_key ||
    serverStatus.has_openrouter_key ||
    serverStatus.has_anthropic_key ||
    serverStatus.has_litellm_key;
  const hasNewKeys =
    keys.openai_key.trim() ||
    keys.openrouter_key.trim() ||
    keys.anthropic_key.trim() ||
    keys.litellm_key.trim() ||
    keys.sec_gemini_key.trim();

  return (
    <div className="modal-overlay" role="dialog" aria-modal="true" aria-labelledby="modal-title">
      <div className="modal-content card glass">
        <div className="modal-header">
          <div className="header-title">
            <Key size={20} className="accent" />
            <h2 id="modal-title">API Configuration</h2>
          </div>
          <button
            className="close-btn"
            onClick={onClose}
            aria-label="Close"
          >
            <X size={20} />
          </button>
        </div>

        <div className="modal-body">
          {loading ? (
            <div className="loading-state">
              <Loader size={24} className="spin" />
              <span>Loading settings...</span>
            </div>
          ) : (
            <>
              <div className="info-box">
                <ShieldCheck size={18} />
                <p>Keys are stored encrypted on the server and persist across browser sessions and Docker restarts.</p>
              </div>

              {error && (
                <div className="error-box">
                  <AlertTriangle size={16} />
                  <span>{error}</span>
                  <button
                    onClick={loadSettings}
                    aria-label="Refresh settings"
                  >
                    <RefreshCw size={14} />
                  </button>
                </div>
              )}

              {renderInputGroup(
                'openrouter',
                'OpenRouter API Key (Recommended)',
                keys.openrouter_key,
                (e) => setKeys({...keys, openrouter_key: e.target.value}),
                serverStatus.has_openrouter_key ? "Enter new key to replace..." : "sk-or-v1-...",
                true,
                "Used for diverse model routing. Best for multi-provider access."
              )}

              {renderInputGroup(
                'openai',
                'OpenAI API Key',
                keys.openai_key,
                (e) => setKeys({...keys, openai_key: e.target.value}),
                serverStatus.has_openai_key ? "Enter new key to replace..." : "sk-..."
              )}

              {renderInputGroup(
                'litellm',
                'LiteLLM API Key',
                keys.litellm_key,
                (e) => setKeys({...keys, litellm_key: e.target.value}),
                serverStatus.has_litellm_key ? "Enter new key to replace..." : "litellm-...",
                false,
                "Used for LiteLLM gateway access when configured."
              )}

              {renderInputGroup(
                'anthropic',
                'Anthropic API Key',
                keys.anthropic_key,
                (e) => setKeys({...keys, anthropic_key: e.target.value}),
                serverStatus.has_anthropic_key ? "Enter new key to replace..." : "sk-ant-..."
              )}

              {renderInputGroup(
                'sec_gemini',
                'Sec-Gemini API Key',
                keys.sec_gemini_key,
                (e) => setKeys({...keys, sec_gemini_key: e.target.value}),
                serverStatus.has_sec_gemini_key ? "Enter new key to replace..." : "sg-...",
                false,
                "Enable Sec-Gemini sessions for threat intelligence tasks."
              )}

              {!hasAnyKey && !hasNewKeys && (
                <div className="warning-box">
                  <AlertTriangle size={16} />
                  <span>You must provide at least one key to start sessions.</span>
                </div>
              )}
            </>
          )}
        </div>

        <div className="modal-footer">
          <button className="btn btn-muted" onClick={onClose}>Cancel</button>
          <button
            className="btn btn-primary"
            onClick={handleSave}
            disabled={saving || loading || !hasNewKeys}
          >
            {saved ? 'Saved!' : saving ? 'Saving...' : 'Save Configuration'}
          </button>
        </div>
      </div>

      <style jsx>{`
        .modal-overlay {
          position: fixed; top: 0; left: 0; right: 0; bottom: 0;
          background: rgba(0,0,0,0.8); backdrop-filter: blur(4px);
          display: flex; align-items: center; justify-content: center; z-index: 1000;
        }
        .modal-content { width: 500px; padding: 2rem; border: 1px solid var(--border-color); }
        .modal-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 2rem; }
        .header-title { display: flex; align-items: center; gap: 12px; }
        .header-title h2 { font-size: 1.25rem; margin: 0; }
        .close-btn { background: none; border: none; color: var(--text-muted); cursor: pointer; }

        .info-box { display: flex; gap: 12px; padding: 12px; background: rgba(59, 130, 246, 0.1); border-radius: 8px; margin-bottom: 1.5rem; color: var(--accent-primary); font-size: 0.85rem; line-height: 1.4; }
        .warning-box { display: flex; align-items: center; gap: 8px; padding: 10px; background: rgba(239, 68, 68, 0.1); border-radius: 6px; color: var(--error); font-size: 0.8rem; margin-top: 1rem; }
        .error-box { display: flex; align-items: center; gap: 8px; padding: 10px; background: rgba(239, 68, 68, 0.1); border-radius: 6px; color: var(--error); font-size: 0.8rem; margin-bottom: 1rem; }
        .error-box button { background: none; border: none; color: inherit; cursor: pointer; margin-left: auto; }

        .loading-state { display: flex; align-items: center; justify-content: center; gap: 12px; padding: 3rem; color: var(--text-muted); }

        .form-group { margin-bottom: 1.5rem; display: flex; flex-direction: column; gap: 8px; }
        .form-group label { font-size: 0.85rem; font-weight: 600; color: var(--text-secondary); }
        .input-with-button { display: flex; gap: 8px; }

        .password-wrapper { flex: 1; position: relative; display: flex; align-items: center; }
        .password-wrapper input { width: 100%; background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 6px; padding: 10px 36px 10px 10px; color: var(--text-primary); font-size: 0.95rem; }
        .visibility-toggle { position: absolute; right: 10px; color: var(--text-muted); background: none; border: none; cursor: pointer; padding: 0; display: flex; align-items: center; }
        .visibility-toggle:hover { color: var(--text-primary); }

        .hint { font-size: 0.75rem; color: var(--text-muted); }

        .key-status { display: flex; align-items: center; gap: 6px; font-size: 0.8rem; padding: 6px 10px; border-radius: 4px; }
        .key-status.configured { background: rgba(34, 197, 94, 0.1); color: var(--success); }
        .delete-key-btn { background: none; border: none; color: inherit; cursor: pointer; margin-left: auto; opacity: 0.6; }
        .delete-key-btn:hover { opacity: 1; }

        .test-btn { padding: 8px 12px; border-radius: 6px; border: 1px solid var(--border-color); background: var(--bg-tertiary); color: var(--text-secondary); cursor: pointer; font-size: 0.85rem; min-width: 60px; display: flex; align-items: center; justify-content: center; }
        .test-btn:hover:not(:disabled) { background: var(--bg-secondary); }
        .test-btn:disabled { opacity: 0.5; cursor: not-allowed; }
        .test-btn.valid { background: rgba(34, 197, 94, 0.1); color: var(--success); border-color: var(--success); }
        .test-btn.invalid { background: rgba(239, 68, 68, 0.1); color: var(--error); border-color: var(--error); }
        .test-btn.testing { background: rgba(59, 130, 246, 0.1); color: var(--accent-primary); }

        .spin { animation: spin 1s linear infinite; }
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }

        .modal-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 1rem; }
      `}</style>
    </div>
  );
};

export default ApiKeysModal;
