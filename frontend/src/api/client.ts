import axios from "axios";
import type {
  EarningsEvent,
  PaginatedEarnings,
  PaginatedSentiment,
  PaginatedSignals,
  SentimentScore,
  SentimentSummary,
  WatchlistEntry,
} from "./types";

const http = axios.create({
  baseURL: "/api",
  headers: { "Content-Type": "application/json" },
});

// ── Watchlist ────────────────────────────────────────────────────────────────

export const getWatchlist = (): Promise<WatchlistEntry[]> =>
  http.get<WatchlistEntry[]>("/watchlist").then((r) => r.data);

export const addToWatchlist = (symbol: string, notes?: string): Promise<WatchlistEntry> =>
  http.post<WatchlistEntry>("/watchlist", { symbol, notes }).then((r) => r.data);

export const removeFromWatchlist = (symbol: string): Promise<void> =>
  http.delete(`/watchlist/${symbol}`).then(() => undefined);

// ── Signals ──────────────────────────────────────────────────────────────────

export const getSignals = (params?: {
  symbol?: string;
  signal_type?: string;
  page?: number;
}): Promise<PaginatedSignals> =>
  http.get<PaginatedSignals>("/signals", { params }).then((r) => r.data);

export const detectSignals = (symbol: string): Promise<PaginatedSignals["items"]> =>
  http.post<PaginatedSignals["items"]>(`/signals/detect/${symbol}`).then((r) => r.data);

// ── Sentiment ────────────────────────────────────────────────────────────────

export const getSentiment = (params?: {
  symbol?: string;
  source?: string;
  page?: number;
}): Promise<PaginatedSentiment> =>
  http.get<PaginatedSentiment>("/sentiment", { params }).then((r) => r.data);

export const getSentimentSummary = (symbol: string): Promise<SentimentSummary> =>
  http.get<SentimentSummary>(`/sentiment/${symbol}/summary`).then((r) => r.data);

export const analyzeSentiment = (symbol: string): Promise<SentimentScore[]> =>
  http.post<SentimentScore[]>(`/sentiment/analyze/${symbol}`).then((r) => r.data);

// ── Earnings ─────────────────────────────────────────────────────────────────

export const getEarnings = (params?: {
  symbol?: string;
  page?: number;
}): Promise<PaginatedEarnings> =>
  http.get<PaginatedEarnings>("/earnings", { params }).then((r) => r.data);

export const refreshEarnings = (symbol: string): Promise<EarningsEvent[]> =>
  http.post<EarningsEvent[]>(`/earnings/refresh/${symbol}`).then((r) => r.data);
