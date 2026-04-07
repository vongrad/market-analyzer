export interface WatchlistEntry {
  id: number;
  symbol: string;
  notes: string | null;
}

export interface Signal {
  id: number;
  symbol: string;
  signal_type: "volume_spike" | "gap_up" | "gap_down";
  value: number;
  threshold: number;
  date: string;
  detected_at: string;
}

export interface PaginatedSignals {
  items: Signal[];
  total: number;
  page: number;
  page_size: number;
}

export interface SentimentScore {
  id: number;
  symbol: string;
  source: "news" | "reddit" | "stocktwits";
  source_url: string | null;
  text: string;
  score: number;
  label: "positive" | "negative" | "neutral";
  scored_at: string;
}

export interface SentimentSummary {
  symbol: string;
  mean_score: number;
  count: number;
  positive: number;
  negative: number;
  neutral: number;
}

export interface PaginatedSentiment {
  items: SentimentScore[];
  total: number;
  page: number;
  page_size: number;
}

export interface EarningsEvent {
  id: number;
  symbol: string;
  report_date: string;
  fiscal_quarter: string | null;
  eps_estimate: number | null;
  eps_actual: number | null;
  surprise_pct: number | null;
}

export interface PaginatedEarnings {
  items: EarningsEvent[];
  total: number;
  page: number;
  page_size: number;
}
