/**
 * Chat types
 */

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  created_at?: string;
}

export interface ChatSession {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ChatHistory {
  session: ChatSession;
  messages: ChatMessage[];
}

export interface ChatRequest {
  message: string;
  session_id?: string | null;
}

export interface ChatResponse {
  session_id: string;
  message: ChatMessage;
  response: ChatMessage;
}

export interface StreamingToken {
  session_id?: string;
  token?: string;
  done?: boolean;
  error?: string;
}

export interface ChatState {
  sessions: ChatSession[];
  currentSession: ChatSession | null;
  messages: ChatMessage[];
  isLoading: boolean;
  isStreaming: boolean;
  streamingContent: string;
}
