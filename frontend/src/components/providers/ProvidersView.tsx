/**
 * Provider search view
 */

import { useState } from 'react';
import { Button, CardSkeleton } from '../common';
import { searchProviders } from '../../services/providers';
import type { Provider, ProviderSearchParams } from '../../types/providers';
import './ProvidersView.css';

export function ProvidersView() {
  const [providers, setProviders] = useState<Provider[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);

  const [specialty, setSpecialty] = useState('');
  const [city, setCity] = useState('');
  const [state, setState] = useState('');

  const handleSearch = async () => {
    const params: ProviderSearchParams = {};
    if (specialty) params.specialty = specialty;
    if (city) params.city = city;
    if (state) params.state = state;
    params.limit = 20;

    try {
      setIsLoading(true);
      setHasSearched(true);
      const data = await searchProviders(params);
      setProviders(data);
    } catch (error) {
      console.error('Failed to search providers:', error);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="providers-view">
      <div className="providers-header">
        <h1 className="providers-title">Find Healthcare Providers</h1>
        <p className="providers-subtitle">Search for doctors, specialists, and healthcare facilities</p>
      </div>

      {/* Search Form */}
      <div className="search-form">
        <div className="search-fields">
          <div className="search-field">
            <label className="search-label">Specialty</label>
            <input
              type="text"
              className="search-input"
              placeholder="e.g., Cardiology, Dermatology"
              value={specialty}
              onChange={(e) => setSpecialty(e.target.value)}
            />
          </div>
          <div className="search-field">
            <label className="search-label">City</label>
            <input
              type="text"
              className="search-input"
              placeholder="e.g., San Francisco"
              value={city}
              onChange={(e) => setCity(e.target.value)}
            />
          </div>
          <div className="search-field">
            <label className="search-label">State</label>
            <input
              type="text"
              className="search-input"
              placeholder="e.g., CA"
              value={state}
              onChange={(e) => setState(e.target.value)}
            />
          </div>
        </div>
        <Button onClick={handleSearch} isLoading={isLoading}>
          Search Providers
        </Button>
      </div>

      {/* Results */}
      <div className="providers-results">
        {isLoading ? (
          <div className="provider-grid">
            <CardSkeleton />
            <CardSkeleton />
            <CardSkeleton />
          </div>
        ) : !hasSearched ? (
          <div className="providers-empty">
            <div className="empty-icon">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                <circle cx="11" cy="11" r="8" />
                <path d="M21 21l-4.35-4.35" />
              </svg>
            </div>
            <p>Enter search criteria to find providers</p>
          </div>
        ) : providers.length === 0 ? (
          <div className="providers-empty">
            <p>No providers found matching your criteria</p>
          </div>
        ) : (
          <div className="provider-grid">
            {providers.map((provider) => (
              <div key={provider.npi} className="provider-card">
                <div className="provider-avatar">
                  {provider.name.split(' ').slice(0, 2).map(n => n[0]).join('')}
                </div>
                <div className="provider-info">
                  <h3 className="provider-name">
                    {provider.name}
                    {provider.credential && <span className="provider-credential">, {provider.credential}</span>}
                  </h3>
                  <p className="provider-specialty">{provider.specialty || 'Healthcare Provider'}</p>
                  {provider.address && (
                    <p className="provider-address">
                      {provider.address.city}, {provider.address.state}
                    </p>
                  )}
                </div>
                <Button size="sm" variant="secondary">
                  View Details
                </Button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
