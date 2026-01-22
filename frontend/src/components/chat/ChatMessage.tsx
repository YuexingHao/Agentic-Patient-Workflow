/**
 * Individual chat message component
 */

import ReactMarkdown from 'react-markdown';
import './ChatMessage.css';

interface ChatMessageProps {
  role: 'user' | 'assistant';
  content: string;
  isStreaming?: boolean;
  timestamp?: Date;
}

export function ChatMessage({ role, content, isStreaming = false, timestamp }: ChatMessageProps) {
  const isUser = role === 'user';

  return (
    <div className={`chat-message chat-message-${role} ${isStreaming ? 'streaming' : ''}`}>
      <div className="message-avatar">
        {isUser ? (
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" />
            <circle cx="12" cy="7" r="4" />
          </svg>
        ) : (
          <span className="assistant-avatar">N</span>
        )}
      </div>
      <div className="message-content-wrapper">
        <div className="message-header">
          <span className="message-sender">{isUser ? 'You' : 'Novitas'}</span>
          {timestamp && (
            <span className="message-time">
              {timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
            </span>
          )}
        </div>
        <div className="message-content">
          <ReactMarkdown>{content}</ReactMarkdown>
          {isStreaming && <span className="cursor" />}
        </div>
      </div>
    </div>
  );
}
