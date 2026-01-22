/**
 * Authentication types
 */

export interface MedicalCondition {
  name: string;
  diagnosed_date?: string | null;
}

export interface Medication {
  name: string;
  dosage?: string | null;
  frequency?: string | null;
}

export interface Allergy {
  allergen: string;
  severity?: string | null;
}

export interface MedicalRecord {
  conditions?: MedicalCondition[];
  medications?: Medication[];
  allergies?: Allergy[];
}

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  date_of_birth?: string | null;
  is_active: boolean;
  is_verified: boolean;
  onboarding_completed: boolean;
  created_at: string;
  medical_record?: MedicalRecord | null;
}

export interface Token {
  access_token: string;
  token_type: string;
  expires_at: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
}

export interface AuthResponse {
  user: User;
  access_token: string;
  token_type: string;
}

export interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}
