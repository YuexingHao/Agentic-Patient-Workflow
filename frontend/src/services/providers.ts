/**
 * Providers service for healthcare provider search
 */

import { api } from './api';
import type { Provider, ProviderSearchParams } from '../types/providers';

export async function searchProviders(
  params: ProviderSearchParams
): Promise<Provider[]> {
  const queryParams = new URLSearchParams();

  if (params.specialty) queryParams.set('specialty', params.specialty);
  if (params.city) queryParams.set('city', params.city);
  if (params.state) queryParams.set('state', params.state);
  if (params.postal_code) queryParams.set('postal_code', params.postal_code);
  if (params.first_name) queryParams.set('first_name', params.first_name);
  if (params.last_name) queryParams.set('last_name', params.last_name);
  if (params.limit) queryParams.set('limit', params.limit.toString());

  const query = queryParams.toString();
  const endpoint = `/providers/search${query ? `?${query}` : ''}`;

  return api.get<Provider[]>(endpoint);
}

export async function getProvider(npi: string): Promise<Provider> {
  return api.get<Provider>(`/providers/${npi}`);
}
