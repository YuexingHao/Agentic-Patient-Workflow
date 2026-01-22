/**
 * Provider types
 */

export interface ProviderAddress {
  address_1: string;
  address_2?: string | null;
  city: string;
  state: string;
  postal_code: string;
  telephone_number?: string | null;
}

export interface Provider {
  npi: string;
  name: string;
  credential?: string | null;
  specialty?: string | null;
  taxonomy_code?: string | null;
  address?: ProviderAddress | null;
  enumeration_date?: string | null;
  is_organization: boolean;
  average_cost?: number | null;
  quality_rating?: number | null;
}

export interface ProviderSearchParams {
  specialty?: string;
  city?: string;
  state?: string;
  postal_code?: string;
  first_name?: string;
  last_name?: string;
  limit?: number;
}

export interface ProvidersState {
  providers: Provider[];
  isLoading: boolean;
  searchParams: ProviderSearchParams;
  selectedProvider: Provider | null;
}
