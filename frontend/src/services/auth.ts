/**
 * Authentication service
 */

import { api } from './api';
import type { User, Token, LoginRequest, RegisterRequest } from '../types/auth';

export async function login(credentials: LoginRequest): Promise<Token> {
  const token = await api.post<Token>('/auth/login', credentials);
  api.setToken(token.access_token);
  return token;
}

export async function register(data: RegisterRequest): Promise<Token> {
  const token = await api.post<Token>('/auth/register', data);
  api.setToken(token.access_token);
  return token;
}

export async function getCurrentUser(): Promise<User> {
  return api.get<User>('/auth/me');
}

export async function logout(): Promise<void> {
  await api.post('/auth/logout');
  api.setToken(null);
}

export function getStoredToken(): string | null {
  return api.getToken();
}

export function clearAuth(): void {
  api.setToken(null);
}
