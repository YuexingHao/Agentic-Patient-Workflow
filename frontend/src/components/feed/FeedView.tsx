/**
 * Dashboard/Feed view with recommendation cards
 */

import { useState, useEffect } from 'react';
import { CardSkeleton } from '../common';
import { useAuth } from '../../contexts';
import { getFeed } from '../../services/feed';
import type { RecommendationCard } from '../../types/feed';
import './FeedView.css';

export function FeedView() {
  const { user } = useAuth();
  const [cards, setCards] = useState<RecommendationCard[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [filter, setFilter] = useState<string>('all');

  useEffect(() => {
    if (user?.id) {
      loadFeed();
    }
  }, [user?.id]);

  const loadFeed = async () => {
    if (!user?.id) return;

    try {
      setIsLoading(true);
      const data = await getFeed(user.id);
      setCards(data);
    } catch (error) {
      console.error('Failed to load feed:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const filteredCards = filter === 'all'
    ? cards
    : cards.filter(card => card.card_type === filter);

  const filters = [
    { value: 'all', label: 'All' },
    { value: 'price_arbitrage', label: 'Savings' },
    { value: 'benefit_discovery', label: 'Benefits' },
    { value: 'preventive_care', label: 'Preventive' },
    { value: 'error_detection', label: 'Alerts' },
  ];

  const totalSavings = cards.reduce((sum, card) => sum + (card.potential_savings || 0), 0);

  return (
    <div className="feed-view">
      <div className="feed-header">
        <div>
          <h1 className="feed-title">Your Health Dashboard</h1>
          <p className="feed-subtitle">Personalized recommendations based on your health data</p>
        </div>
      </div>

      {/* Stats */}
      <div className="stats-grid">
        <div className="stat-card">
          <span className="stat-value">{cards.length}</span>
          <span className="stat-label">Recommendations</span>
        </div>
        <div className="stat-card stat-card-highlight">
          <span className="stat-value">${totalSavings.toLocaleString()}</span>
          <span className="stat-label">Potential Savings</span>
        </div>
        <div className="stat-card">
          <span className="stat-value">{cards.filter(c => c.priority === 'high').length}</span>
          <span className="stat-label">High Priority</span>
        </div>
      </div>

      {/* Filters */}
      <div className="filter-tabs">
        {filters.map((f) => (
          <button
            key={f.value}
            className={`filter-tab ${filter === f.value ? 'filter-tab-active' : ''}`}
            onClick={() => setFilter(f.value)}
          >
            {f.label}
          </button>
        ))}
      </div>

      {/* Cards */}
      <div className="card-grid">
        {isLoading ? (
          <>
            <CardSkeleton />
            <CardSkeleton />
            <CardSkeleton />
          </>
        ) : filteredCards.length === 0 ? (
          <div className="feed-empty">
            <p>No recommendations found</p>
          </div>
        ) : (
          filteredCards.map((card) => (
            <div key={card.card_id} className={`recommendation-card priority-${card.priority}`}>
              <div className="card-header">
                <span className={`card-badge badge-${card.card_type}`}>
                  {card.card_type.replace('_', ' ')}
                </span>
                {card.potential_savings && card.potential_savings > 0 && (
                  <span className="card-savings">
                    Save ${card.potential_savings}
                  </span>
                )}
              </div>
              <h3 className="card-title">{card.title}</h3>
              <p className="card-description">{card.description}</p>
              <div className="card-actions">
                {card.actions.map((action, idx) => (
                  <button
                    key={idx}
                    className={`card-action ${action.action_type === 'book' ? 'card-action-primary' : ''}`}
                  >
                    {action.label}
                  </button>
                ))}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
