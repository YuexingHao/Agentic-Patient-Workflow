/**
 * Main chat view component
 */

import { useState, useEffect, useCallback } from 'react';
import { ChatSidebar } from './ChatSidebar';
import { MessageList } from './MessageList';
import { MessageInput } from './MessageInput';
import { getSessions, getSession, deleteSession, streamMessage } from '../../services/chat';
import type { ChatSession, ChatMessage } from '../../types/chat';
import './ChatView.css';

export function ChatView() {
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoadingSessions, setIsLoadingSessions] = useState(true);
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');

  // Load sessions on mount
  useEffect(() => {
    loadSessions();
  }, []);

  const loadSessions = async () => {
    try {
      setIsLoadingSessions(true);
      const data = await getSessions();
      setSessions(data);
    } catch (error) {
      console.error('Failed to load sessions:', error);
    } finally {
      setIsLoadingSessions(false);
    }
  };

  const loadSession = async (sessionId: string) => {
    try {
      setIsLoadingMessages(true);
      const data = await getSession(sessionId);
      setMessages(data.messages);
      setCurrentSessionId(sessionId);
    } catch (error) {
      console.error('Failed to load session:', error);
    } finally {
      setIsLoadingMessages(false);
    }
  };

  const handleSelectSession = (sessionId: string) => {
    loadSession(sessionId);
  };

  const handleNewChat = () => {
    setCurrentSessionId(null);
    setMessages([]);
    setStreamingContent('');
  };

  const handleDeleteSession = async (sessionId: string) => {
    try {
      await deleteSession(sessionId);
      setSessions(sessions.filter((s) => s.id !== sessionId));
      if (currentSessionId === sessionId) {
        handleNewChat();
      }
    } catch (error) {
      console.error('Failed to delete session:', error);
    }
  };

  const handleSendMessage = useCallback(async (message: string) => {
    // Add user message immediately
    const userMessage: ChatMessage = {
      role: 'user',
      content: message,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setIsStreaming(true);
    setStreamingContent('');

    // Track accumulated content locally to avoid closure issues
    let accumulatedContent = '';

    try {
      let newSessionId = currentSessionId;

      // Stream the response
      for await (const token of streamMessage(message, currentSessionId)) {
        if (token.session_id && !newSessionId) {
          newSessionId = token.session_id;
          setCurrentSessionId(newSessionId);
        }

        if (token.token) {
          accumulatedContent += token.token;
          setStreamingContent(accumulatedContent);
        }

        if (token.done) {
          // Add the complete assistant message
          const assistantMessage: ChatMessage = {
            role: 'assistant',
            content: accumulatedContent,
            created_at: new Date().toISOString(),
          };
          setMessages((prev) => [...prev, assistantMessage]);
          setStreamingContent('');
          accumulatedContent = '';

          // Reload sessions to get updated list
          loadSessions();
        }

        if (token.error) {
          console.error('Stream error:', token.error);
        }
      }
    } catch (error) {
      console.error('Failed to send message:', error);
      // If we have accumulated content, add it as a message
      if (accumulatedContent) {
        const assistantMessage: ChatMessage = {
          role: 'assistant',
          content: accumulatedContent,
          created_at: new Date().toISOString(),
        };
        setMessages((prev) => [...prev, assistantMessage]);
      }
    } finally {
      setIsStreaming(false);
      setStreamingContent('');
    }
  }, [currentSessionId]);

  return (
    <div className="chat-view">
      <ChatSidebar
        sessions={sessions}
        currentSessionId={currentSessionId}
        onSelectSession={handleSelectSession}
        onNewChat={handleNewChat}
        onDeleteSession={handleDeleteSession}
        isLoading={isLoadingSessions}
      />
      <div className="chat-main">
        <MessageList
          messages={messages}
          isLoading={isLoadingMessages}
          streamingContent={streamingContent}
        />
        <MessageInput
          onSend={handleSendMessage}
          isLoading={isStreaming}
          placeholder="Ask about your health, find providers, or explore your benefits..."
        />
      </div>
    </div>
  );
}
