/**
 * Feed and recommendation card types
 */

export type CardPriority = 'low' | 'medium' | 'high' | 'urgent';

export type CardType =
  | 'price_arbitrage'
  | 'benefit_discovery'
  | 'error_detection'
  | 'preventive_care';

export interface ActionButton {
  label: string;
  action_type: 'book' | 'call' | 'view' | 'dismiss';
  action_data: Record<string, unknown>;
}

export interface RecommendationCard {
  card_id: string;
  card_type: CardType;
  title: string;
  description: string;
  priority: CardPriority;
  icon: string;
  potential_savings?: number | null;
  actions: ActionButton[];
  metadata: Record<string, unknown>;
  created_at: string;
  expires_at?: string | null;
}

export interface FeedStats {
  total_recommendations: number;
  total_potential_savings: number;
  by_type: Record<CardType, number>;
  by_priority: Record<CardPriority, number>;
}

export interface FeedState {
  cards: RecommendationCard[];
  isLoading: boolean;
  filter: CardType | 'all';
  stats: FeedStats | null;
}
