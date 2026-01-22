/**
 * Chat panel - expanded chat overlay
 * Shows full chat experience with message history, session sidebar, and input
 */

import { useEffect, useRef, useState } from 'react';
import { useChat } from '../../contexts';
import { MessageList } from './MessageList';
import { MessageInput } from './MessageInput';
import './ChatPanel.css';

export function ChatPanel() {
  const {
    isChatOpen,
    closeChat,
    messages,
    isLoadingMessages,
    isStreaming,
    streamingContent,
    sendMessage,
    sessions,
    currentSessionId,
    selectSession,
    newChat,
    loadSessions,
    isLoadingSessions,
    removeSession,
    showHistoryOnOpen,
    clearHistoryFlag,
  } = useChat();

  const [showSidebar, setShowSidebar] = useState(false);
  const panelRef = useRef<HTMLDivElement>(null);

  // Load sessions when panel opens
  useEffect(() => {
    if (isChatOpen) {
      loadSessions();
    }
  }, [isChatOpen, loadSessions]);

  // Open sidebar if showHistoryOnOpen flag is set
  useEffect(() => {
    if (isChatOpen && showHistoryOnOpen) {
      setShowSidebar(true);
      clearHistoryFlag();
    }
  }, [isChatOpen, showHistoryOnOpen, clearHistoryFlag]);

  // Handle escape key to close
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isChatOpen) {
        if (showSidebar) {
          setShowSidebar(false);
        } else {
          closeChat();
        }
      }
    };

    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [isChatOpen, closeChat, showSidebar]);

  // Handle backdrop click
  const handleBackdropClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget) {
      closeChat();
    }
  };

  // Handle session selection
  const handleSelectSession = async (sessionId: string) => {
    await selectSession(sessionId);
    setShowSidebar(false);
  };

  // Handle new chat
  const handleNewChat = () => {
    newChat();
    setShowSidebar(false);
  };

  // Handle delete session
  const handleDeleteSession = async (e: React.MouseEvent, sessionId: string) => {
    e.stopPropagation();
    await removeSession(sessionId);
  };

  // Get current session title
  const currentSession = sessions.find((s) => s.id === currentSessionId);
  const headerTitle = currentSession?.title || 'New Chat';

  // Format date for session display
  const formatDate = (date: Date | string) => {
    const d = new Date(date);
    const now = new Date();
    const diff = now.getTime() - d.getTime();
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));

    if (days === 0) return 'Today';
    if (days === 1) return 'Yesterday';
    if (days < 7) return `${days} days ago`;
    return d.toLocaleDateString();
  };

  if (!isChatOpen) {
    return null;
  }

  return (
    <div className="chat-panel-overlay" onClick={handleBackdropClick}>
      <div className={`chat-panel ${showSidebar ? 'with-sidebar' : ''}`} ref={panelRef}>
        {/* Sidebar for session history */}
        <div className={`chat-panel-sidebar ${showSidebar ? 'open' : ''}`}>
          <div className="sidebar-header">
            <h3>Conversations</h3>
            <button
              className="sidebar-close-btn"
              onClick={() => setShowSidebar(false)}
              aria-label="Close sidebar"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          </div>

          <button className="new-chat-btn" onClick={handleNewChat}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="12" y1="5" x2="12" y2="19" />
              <line x1="5" y1="12" x2="19" y2="12" />
            </svg>
            New Chat
          </button>

          <div className="sessions-list">
            {isLoadingSessions ? (
              <div className="sessions-loading">Loading conversations...</div>
            ) : sessions.length === 0 ? (
              <div className="sessions-empty">No previous conversations</div>
            ) : (
              sessions.map((session) => (
                <div
                  key={session.id}
                  className={`session-item ${session.id === currentSessionId ? 'active' : ''}`}
                  onClick={() => handleSelectSession(session.id)}
                >
                  <div className="session-icon">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                    </svg>
                  </div>
                  <div className="session-info">
                    <span className="session-title">{session.title}</span>
                    <span className="session-date">{formatDate(session.updated_at)}</span>
                  </div>
                  <button
                    className="session-delete-btn"
                    onClick={(e) => handleDeleteSession(e, session.id)}
                    aria-label="Delete conversation"
                  >
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <polyline points="3 6 5 6 21 6" />
                      <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                    </svg>
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Main chat area */}
        <div className="chat-panel-main">
          {/* Header */}
          <div className="chat-panel-header">
            <button
              className="chat-panel-back"
              onClick={closeChat}
              aria-label="Close chat"
            >
              <svg
                width="24"
                height="24"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M19 12H5" />
                <polyline points="12 19 5 12 12 5" />
              </svg>
            </button>

            <div className="chat-panel-title">
              <span className="chat-panel-title-text">{headerTitle}</span>
              <span className="chat-panel-subtitle">Health Assistant</span>
            </div>

            {/* History button */}
            <button
              className="chat-panel-history-btn"
              onClick={() => setShowSidebar(!showSidebar)}
              aria-label="View conversation history"
              title="Conversation history"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <circle cx="12" cy="12" r="10" />
                <polyline points="12 6 12 12 16 14" />
              </svg>
              {sessions.length > 0 && (
                <span className="history-badge">{sessions.length}</span>
              )}
            </button>
          </div>

          {/* Messages */}
          <div className="chat-panel-messages">
            <MessageList
              messages={messages}
              isLoading={isLoadingMessages}
              streamingContent={streamingContent}
            />
          </div>

          {/* Input */}
          <div className="chat-panel-input">
            <MessageInput
              onSend={sendMessage}
              isLoading={isStreaming}
              placeholder="Ask about your health..."
            />
          </div>
        </div>
      </div>

      {/* Sidebar backdrop for mobile */}
      {showSidebar && (
        <div
          className="sidebar-backdrop"
          onClick={() => setShowSidebar(false)}
        />
      )}
    </div>
  );
}
