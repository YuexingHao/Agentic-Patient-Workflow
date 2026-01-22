/**
 * Floating chat input - pill-shaped input bar fixed at bottom of screen
 * Like ChatGPT's "Ask ChatGPT" floating pill
 */

import { useState, useRef, useEffect } from 'react';
import { useChat } from '../../contexts';
import './FloatingChatInput.css';

export function FloatingChatInput() {
  const {
    isChatOpen,
    openChat,
    openChatWithHistory,
    sendMessage,
    isStreaming,
    sessions,
    loadSessions,
  } = useChat();
  const [inputValue, setInputValue] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);

  // Load sessions on mount to show count
  useEffect(() => {
    loadSessions();
  }, [loadSessions]);

  // Handle form submission
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const message = inputValue.trim();
    if (!message || isStreaming) return;

    setInputValue('');
    openChat(); // Open chat panel to show response
    await sendMessage(message);
  };

  // Handle input focus - optionally expand to full chat
  const handleInputFocus = () => {
    // Could open chat immediately on focus, but we'll let user type first
  };

  // Handle click on the pill container
  const handlePillClick = () => {
    inputRef.current?.focus();
  };

  // Handle history button click
  const handleHistoryClick = (e: React.MouseEvent) => {
    e.stopPropagation(); // Don't trigger pill click
    openChatWithHistory();
  };

  // Don't render when chat panel is open
  if (isChatOpen) {
    return null;
  }

  return (
    <div className="floating-chat-input-container">
      <form className="floating-chat-input" onSubmit={handleSubmit} onClick={handlePillClick}>
        <div className="floating-chat-icon">
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
          </svg>
        </div>
        <input
          ref={inputRef}
          type="text"
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onFocus={handleInputFocus}
          placeholder="Ask about your health..."
          className="floating-chat-input-field"
          disabled={isStreaming}
        />

        {/* History button */}
        {sessions.length > 0 && (
          <button
            type="button"
            className="floating-chat-history"
            onClick={handleHistoryClick}
            aria-label="View conversation history"
            title={`${sessions.length} conversation${sessions.length === 1 ? '' : 's'}`}
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <circle cx="12" cy="12" r="10" />
              <polyline points="12 6 12 12 16 14" />
            </svg>
            <span className="history-count">{sessions.length}</span>
          </button>
        )}

        <button
          type="submit"
          className="floating-chat-send"
          disabled={!inputValue.trim() || isStreaming}
          aria-label="Send message"
        >
          <svg
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <line x1="22" y1="2" x2="11" y2="13" />
            <polygon points="22 2 15 22 11 13 2 9 22 2" />
          </svg>
        </button>
      </form>
    </div>
  );
}
