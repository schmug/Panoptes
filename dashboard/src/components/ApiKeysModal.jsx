import React, { useState, useRef, useEffect } from 'react';
import { X, Key, ShieldCheck, AlertTriangle } from 'lucide-react';

const ApiKeysModal = ({ isOpen, onClose }) => {
  const [keys, setKeys] = useState(() => ({
    openai_key: localStorage.getItem('OPENAI_API_KEY') || '',
    openrouter_key: localStorage.getItem('OPENROUTER_API_KEY') || ''
  }));
  const [saved, setSaved] = useState(false);
  const wasOpen = useRef(false);

  // Reload keys from localStorage when modal transitions from closed to open
  // This is intentional - we need to sync with localStorage on each modal open
  useEffect(() => {
    if (isOpen && !wasOpen.current) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setKeys({
        openai_key: localStorage.getItem('OPENAI_API_KEY') || '',
        openrouter_key: localStorage.getItem('OPENROUTER_API_KEY') || ''
      });
    }
    wasOpen.current = isOpen;
  }, [isOpen]);

  // Close modal on Escape key press
  useEffect(() => {
    const handleEscape = (e) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [onClose]);

  const handleSave = () => {
    localStorage.setItem('OPENAI_API_KEY', keys.openai_key);
    localStorage.setItem('OPENROUTER_API_KEY', keys.openrouter_key);
    setSaved(true);
    setTimeout(() => {
        setSaved(false);
        onClose();
    }, 1500);
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay">
      <div className="modal-content card glass">
        <div className="modal-header">
          <div className="header-title">
            <Key size={20} className="accent" />
            <h2>API Configuration</h2>
          </div>
          <button className="close-btn" onClick={onClose}><X size={20} /></button>
        </div>

        <div className="modal-body">
          <div className="info-box">
            <ShieldCheck size={18} />
            <p>Keys are stored only in your browser's local storage and sent directly to your supervisor backend.</p>
          </div>

          <div className="form-group">
            <label>OpenRouter API Key (Recommended)</label>
            <input 
              type="password" 
              placeholder="sk-or-v1-..." 
              value={keys.openrouter_key}
              onChange={(e) => setKeys({...keys, openrouter_key: e.target.value})}
            />
            <span className="hint">Used for diverse model routing</span>
          </div>

          <div className="form-group">
            <label>OpenAI API Key</label>
            <input 
              type="password" 
              placeholder="sk-..." 
              value={keys.openai_key}
              onChange={(e) => setKeys({...keys, openai_key: e.target.value})}
            />
          </div>

          {!keys.openai_key && !keys.openrouter_key && (
            <div className="warning-box">
                <AlertTriangle size={16} />
                <span>You must provide at least one key to start sessions.</span>
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button className="btn btn-muted" onClick={onClose}>Cancel</button>
          <button className="btn btn-primary" onClick={handleSave}>
            {saved ? 'Saved!' : 'Save Configuration'}
          </button>
        </div>
      </div>

      <style jsx>{`
        .modal-overlay {
          position: fixed; top: 0; left: 0; right: 0; bottom: 0;
          background: rgba(0,0,0,0.8); backdrop-filter: blur(4px);
          display: flex; align-items: center; justify-content: center; z-index: 1000;
        }
        .modal-content { width: 450px; padding: 2rem; border: 1px solid var(--border-color); }
        .modal-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 2rem; }
        .header-title { display: flex; align-items: center; gap: 12px; }
        .header-title h2 { font-size: 1.25rem; margin: 0; }
        .close-btn { background: none; border: none; color: var(--text-muted); cursor: pointer; }
        
        .info-box { display: flex; gap: 12px; padding: 12px; background: rgba(59, 130, 246, 0.1); border-radius: 8px; margin-bottom: 1.5rem; color: var(--accent-primary); font-size: 0.85rem; line-height: 1.4; }
        .warning-box { display: flex; align-items: center; gap: 8px; padding: 10px; background: rgba(239, 68, 68, 0.1); border-radius: 6px; color: var(--error); font-size: 0.8rem; margin-top: 1rem; }

        .form-group { margin-bottom: 1.5rem; display: flex; flex-direction: column; gap: 8px; }
        .form-group label { font-size: 0.85rem; font-weight: 600; color: var(--text-secondary); }
        .form-group input { background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 6px; padding: 10px; color: var(--text-primary); font-size: 0.95rem; }
        .hint { font-size: 0.75rem; color: var(--text-muted); }

        .modal-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 1rem; }
      `}</style>
    </div>
  );
};

export default ApiKeysModal;
