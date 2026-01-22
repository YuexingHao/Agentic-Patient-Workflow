/**
 * Feed service for recommendation cards
 */

import { api } from './api';
import type { RecommendationCard, CardType } from '../types/feed';

export async function getFeed(userId: string): Promise<RecommendationCard[]> {
  return api.get<RecommendationCard[]>(`/feed/${userId}`);
}

export async function getScannerResults(
  userId: string,
  scannerName: CardType
): Promise<RecommendationCard[]> {
  // Map CardType to scanner name format
  const scannerMap: Record<CardType, string> = {
    price_arbitrage: 'price_arbitrage',
    benefit_discovery: 'benefit_discovery',
    error_detection: 'error_detection',
    preventive_care: 'preventive_care',
  };

  const scanner = scannerMap[scannerName];
  return api.get<RecommendationCard[]>(`/feed/${userId}/scanner/${scanner}`);
}

export async function getDemo(): Promise<{
  user: string;
  total_recommendations: number;
  total_potential_savings: string;
  by_scanner: Record<string, { count: number; cards: Array<{ title: string; priority: string; potential_savings: number | null }> }>;
}> {
  return api.get('/demo');
}
