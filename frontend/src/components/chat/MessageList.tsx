/**
 * Message list with auto-scroll
 */

import { useRef, useEffect } from 'react';
import { ChatMessage } from './ChatMessage';
import { MessageSkeleton } from '../common';
import type { ChatMessage as MessageType } from '../../types/chat';
import './MessageList.css';

interface MessageListProps {
  messages: MessageType[];
  isLoading?: boolean;
  streamingContent?: string;
}

export function MessageList({ messages, isLoading = false, streamingContent }: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamingContent]);

  if (messages.length === 0 && !isLoading) {
    return (
      <div className="message-list-empty">
        <div className="empty-icon">
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z" />
          </svg>
        </div>
        <h3 className="empty-title">Start a conversation</h3>
        <p className="empty-description">
          Ask me about your health concerns, finding providers, or understanding your benefits.
        </p>
      </div>
    );
  }

  return (
    <div className="message-list">
      {messages.map((msg, index) => (
        <ChatMessage
          key={index}
          role={msg.role}
          content={msg.content}
          timestamp={msg.created_at ? new Date(msg.created_at) : undefined}
        />
      ))}

      {/* Streaming message */}
      {streamingContent && (
        <ChatMessage
          role="assistant"
          content={streamingContent}
          isStreaming={true}
        />
      )}

      {/* Loading skeleton */}
      {isLoading && !streamingContent && (
        <div className="message-list-loading">
          <MessageSkeleton />
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
