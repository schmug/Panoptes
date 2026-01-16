import React from 'react';
import { motion } from 'framer-motion';

const SkeletonLoader = ({ variant = 'text', count = 1, height = '1rem' }) => {
  const renderSkeleton = () => {
    switch (variant) {
      case 'text':
        return (
          <div className="skeleton-text-container">
            {Array.from({ length: count }).map((_, i) => (
              <motion.div
                key={i}
                className="skeleton-line"
                style={{ height }}
                animate={{
                  opacity: [0.5, 0.8, 0.5],
                }}
                transition={{
                  duration: 1.5,
                  repeat: Infinity,
                  ease: 'easeInOut',
                }}
              />
            ))}
            <style jsx>{`
              .skeleton-text-container {
                display: flex;
                flex-direction: column;
                gap: 0.5rem;
              }
              .skeleton-line {
                background: var(--bg-tertiary);
                border-radius: 4px;
                width: 100%;
              }
            `}</style>
          </div>
        );

      case 'card':
        return (
          <div className="skeleton-card-container">
            {Array.from({ length: count }).map((_, i) => (
              <motion.div
                key={i}
                className="skeleton-card"
                animate={{
                  opacity: [0.5, 0.8, 0.5],
                }}
                transition={{
                  duration: 1.5,
                  repeat: Infinity,
                  ease: 'easeInOut',
                }}
              >
                <div className="skeleton-header">
                  <div className="skeleton-badge" />
                  <div className="skeleton-date" />
                </div>
                <div className="skeleton-title" />
                <div className="skeleton-footer">
                  <div className="skeleton-meta" />
                  <div className="skeleton-action" />
                </div>
              </motion.div>
            ))}
            <style jsx>{`
              .skeleton-card-container {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
                gap: 1.5rem;
              }
              .skeleton-card {
                background: var(--bg-secondary);
                border: 1px solid var(--border-color);
                border-radius: var(--radius-md);
                padding: 1.5rem;
              }
              .skeleton-header {
                display: flex;
                justify-content: space-between;
                margin-bottom: 1rem;
              }
              .skeleton-badge {
                width: 60px;
                height: 18px;
                background: var(--bg-tertiary);
                border-radius: 4px;
              }
              .skeleton-date {
                width: 80px;
                height: 14px;
                background: var(--bg-tertiary);
                border-radius: 4px;
              }
              .skeleton-title {
                width: 70%;
                height: 20px;
                background: var(--bg-tertiary);
                border-radius: 4px;
                margin-bottom: 1rem;
              }
              .skeleton-footer {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding-top: 1rem;
                border-top: 1px solid var(--border-color);
              }
              .skeleton-meta {
                width: 100px;
                height: 14px;
                background: var(--bg-tertiary);
                border-radius: 4px;
              }
              .skeleton-action {
                width: 32px;
                height: 32px;
                background: var(--bg-tertiary);
                border-radius: 50%;
              }
            `}</style>
          </div>
        );

      case 'list':
        return (
          <div className="skeleton-list-container">
            {Array.from({ length: count }).map((_, i) => (
              <motion.div
                key={i}
                className="skeleton-list-item"
                animate={{
                  opacity: [0.5, 0.8, 0.5],
                }}
                transition={{
                  duration: 1.5,
                  repeat: Infinity,
                  ease: 'easeInOut',
                  delay: i * 0.1,
                }}
              >
                <div className="skeleton-icon" />
                <div className="skeleton-content">
                  <div className="skeleton-list-title" />
                  <div className="skeleton-list-subtitle" />
                </div>
              </motion.div>
            ))}
            <style jsx>{`
              .skeleton-list-container {
                display: flex;
                flex-direction: column;
                gap: 0.75rem;
              }
              .skeleton-list-item {
                display: flex;
                align-items: center;
                gap: 1rem;
                padding: 0.75rem;
                background: var(--bg-secondary);
                border: 1px solid var(--border-color);
                border-radius: var(--radius-sm);
              }
              .skeleton-icon {
                width: 40px;
                height: 40px;
                background: var(--bg-tertiary);
                border-radius: 8px;
                flex-shrink: 0;
              }
              .skeleton-content {
                flex: 1;
                display: flex;
                flex-direction: column;
                gap: 0.5rem;
              }
              .skeleton-list-title {
                width: 60%;
                height: 16px;
                background: var(--bg-tertiary);
                border-radius: 4px;
              }
              .skeleton-list-subtitle {
                width: 40%;
                height: 12px;
                background: var(--bg-tertiary);
                border-radius: 4px;
              }
            `}</style>
          </div>
        );

      case 'stats':
        return (
          <div className="skeleton-stats-container">
            {Array.from({ length: count }).map((_, i) => (
              <motion.div
                key={i}
                className="skeleton-stat"
                animate={{
                  opacity: [0.5, 0.8, 0.5],
                }}
                transition={{
                  duration: 1.5,
                  repeat: Infinity,
                  ease: 'easeInOut',
                  delay: i * 0.15,
                }}
              >
                <div className="skeleton-stat-label" />
                <div className="skeleton-stat-value" />
              </motion.div>
            ))}
            <style jsx>{`
              .skeleton-stats-container {
                display: flex;
                flex-direction: column;
                gap: 0.5rem;
              }
              .skeleton-stat {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 0.5rem 0;
              }
              .skeleton-stat-label {
                width: 40%;
                height: 14px;
                background: var(--bg-tertiary);
                border-radius: 4px;
              }
              .skeleton-stat-value {
                width: 25%;
                height: 18px;
                background: var(--bg-tertiary);
                border-radius: 4px;
              }
            `}</style>
          </div>
        );

      default:
        return null;
    }
  };

  return renderSkeleton();
};

export default SkeletonLoader;
