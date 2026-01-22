/**
 * Chat service with streaming support
 */

import { api } from './api';
import type {
  ChatSession,
  ChatHistory,
  ChatRequest,
  ChatResponse,
  StreamingToken,
} from '../types/chat';

export async function sendMessage(
  message: string,
  sessionId?: string | null
): Promise<ChatResponse> {
  const request: ChatRequest = {
    message,
    session_id: sessionId,
  };
  return api.post<ChatResponse>('/chat', request);
}

export async function* streamMessage(
  message: string,
  sessionId?: string | null
): AsyncGenerator<StreamingToken, void, unknown> {
  const request: ChatRequest = {
    message,
    session_id: sessionId,
  };

  for await (const token of api.stream<StreamingToken>('/chat/stream', request)) {
    yield token;
  }
}

export async function getSessions(): Promise<ChatSession[]> {
  return api.get<ChatSession[]>('/chat/sessions');
}

export async function getSession(sessionId: string): Promise<ChatHistory> {
  return api.get<ChatHistory>(`/chat/sessions/${sessionId}`);
}

export async function deleteSession(sessionId: string): Promise<void> {
  await api.delete(`/chat/sessions/${sessionId}`);
}
