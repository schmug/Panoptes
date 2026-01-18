import React, { useState } from 'react';
import { Flag, Clock, Copy, Check } from 'lucide-react';

const CtfFindingCard = ({ challengeName, submission, onCopy }) => {
  const [copied, setCopied] = useState(false);
  const submittedAt = submission.submitted_at
    ? new Date(submission.submitted_at).toLocaleString()
    : 'Unknown';

  const handleCopy = async () => {
    const text = `Challenge: ${challengeName}\nFlag: ${submission.flag}\nSubmitted: ${submittedAt}`;
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
    onCopy?.();
  };

  return (
    <div className="finding-card ctf-card">
      <div className="card-header">
        <div className="card-title-row">
          <Flag size={18} className="icon-success" />
          <span className="card-title">{challengeName}</span>
        </div>
        <button
          className="btn-icon copy-btn"
          onClick={handleCopy}
          title="Copy details"
        >
          {copied ? <Check size={14} className="icon-success" /> : <Copy size={14} />}
        </button>
      </div>
      <div className="flag-display">
        <code>{submission.flag}</code>
      </div>
      <div className="card-meta">
        <Clock size={12} />
        <span>{submittedAt}</span>
      </div>
      <style jsx>{`
        .finding-card {
          background: var(--bg-secondary);
          border: 1px solid var(--border-color);
          border-radius: var(--radius-md);
          padding: 1rem;
          transition: all 0.2s ease;
        }
        .finding-card:hover {
          border-color: var(--accent-primary);
          box-shadow: 0 0 20px rgba(59, 130, 246, 0.1);
        }
        .ctf-card {
          border-left: 3px solid var(--success);
        }
        .card-header {
          display: flex;
          align-items: flex-start;
          justify-content: space-between;
          gap: 1rem;
          margin-bottom: 0.75rem;
        }
        .card-title-row {
          display: flex;
          align-items: center;
          gap: 0.5rem;
        }
        .card-title {
          font-weight: 600;
          font-size: 1rem;
          color: var(--text-primary);
        }
        .icon-success { color: var(--success); }
        .copy-btn {
          color: var(--text-muted);
          opacity: 0.5;
          transition: opacity 0.2s;
        }
        .finding-card:hover .copy-btn {
          opacity: 1;
        }
        .flag-display {
          background: rgba(0, 0, 0, 0.4);
          padding: 0.75rem 1rem;
          border-radius: var(--radius-sm);
          margin-bottom: 0.75rem;
          overflow-x: auto;
        }
        .flag-display code {
          font-family: 'JetBrains Mono', 'Fira Code', monospace;
          font-size: 0.9rem;
          color: var(--success);
          word-break: break-all;
        }
        .card-meta {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          font-size: 0.75rem;
          color: var(--text-muted);
        }
      `}</style>
    </div>
  );
};

export default CtfFindingCard;
