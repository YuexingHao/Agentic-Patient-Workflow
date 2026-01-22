/**
 * API response types and error handling
 */

export interface ApiError {
  error: string;
  message: string;
  details?: Record<string, unknown>;
}

export interface ApiException {
  name: string;
  message: string;
  status: number;
  error?: string;
  details?: Record<string, unknown>;
}

export function createApiException(
  message: string,
  status: number,
  error?: string,
  details?: Record<string, unknown>
): ApiException {
  return {
    name: 'ApiException',
    message,
    status,
    error,
    details,
  };
}

export function apiExceptionFromResponse(data: ApiError, status: number): ApiException {
  return createApiException(data.message, status, data.error, data.details);
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
}
