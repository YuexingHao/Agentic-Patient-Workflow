/**
 * Chat context for global chat state management
 * Enables floating chat input that's accessible from any view
 */

import type { ReactNode } from 'react';
import { createContext, useContext, useState, useCallback } from 'react';
import { getSessions, getSession, deleteSession, streamMessage } from '../services/chat';
import type { ChatSession, ChatMessage } from '../types/chat';

interface ChatContextValue {
  // State
  sessions: ChatSession[];
  currentSessionId: string | null;
  messages: ChatMessage[];
  isLoadingSessions: boolean;
  isLoadingMessages: boolean;
  isStreaming: boolean;
  streamingContent: string;
  isChatOpen: boolean;
  showHistoryOnOpen: boolean;

  // Actions
  openChat: () => void;
  openChatWithHistory: () => void;
  closeChat: () => void;
  toggleChat: () => void;
  loadSessions: () => Promise<void>;
  selectSession: (sessionId: string) => Promise<void>;
  newChat: () => void;
  removeSession: (sessionId: string) => Promise<void>;
  sendMessage: (message: string) => Promise<void>;
  clearHistoryFlag: () => void;
}

const ChatContext = createContext<ChatContextValue | null>(null);

export function ChatProvider({ children }: { children: ReactNode }) {
  // Chat panel open/close state
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [showHistoryOnOpen, setShowHistoryOnOpen] = useState(false);

  // Session state
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);

  // Loading states
  const [isLoadingSessions, setIsLoadingSessions] = useState(false);
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');

  // Panel controls
  const openChat = useCallback(() => {
    setIsChatOpen(true);
  }, []);

  const openChatWithHistory = useCallback(() => {
    setShowHistoryOnOpen(true);
    setIsChatOpen(true);
  }, []);

  const clearHistoryFlag = useCallback(() => {
    setShowHistoryOnOpen(false);
  }, []);

  const closeChat = useCallback(() => {
    setIsChatOpen(false);
  }, []);

  const toggleChat = useCallback(() => {
    setIsChatOpen((prev) => !prev);
  }, []);

  // Load all sessions
  const loadSessions = useCallback(async () => {
    try {
      setIsLoadingSessions(true);
      const data = await getSessions();
      setSessions(data);
    } catch (error) {
      console.error('Failed to load sessions:', error);
    } finally {
      setIsLoadingSessions(false);
    }
  }, []);

  // Select and load a specific session
  const selectSession = useCallback(async (sessionId: string) => {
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
  }, []);

  // Start a new chat
  const newChat = useCallback(() => {
    setCurrentSessionId(null);
    setMessages([]);
    setStreamingContent('');
  }, []);

  // Delete a session
  const removeSession = useCallback(async (sessionId: string) => {
    try {
      await deleteSession(sessionId);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      if (currentSessionId === sessionId) {
        newChat();
      }
    } catch (error) {
      console.error('Failed to delete session:', error);
    }
  }, [currentSessionId, newChat]);

  // Send a message with streaming
  const sendMessage = useCallback(async (message: string) => {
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
    let newSessionId = currentSessionId;

    try {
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
  }, [currentSessionId, loadSessions]);

  return (
    <ChatContext.Provider
      value={{
        // State
        sessions,
        currentSessionId,
        messages,
        isLoadingSessions,
        isLoadingMessages,
        isStreaming,
        streamingContent,
        isChatOpen,
        showHistoryOnOpen,

        // Actions
        openChat,
        openChatWithHistory,
        closeChat,
        toggleChat,
        loadSessions,
        selectSession,
        newChat,
        removeSession,
        sendMessage,
        clearHistoryFlag,
      }}
    >
      {children}
    </ChatContext.Provider>
  );
}

export function useChat() {
  const context = useContext(ChatContext);
  if (!context) {
    throw new Error('useChat must be used within a ChatProvider');
  }
  return context;
}
