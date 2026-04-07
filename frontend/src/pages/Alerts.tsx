import { useEffect, useState } from "react";
import { analyzeSentiment, getSignals, getSentimentSummary } from "@/api/client";
import type { Signal, SentimentSummary } from "@/api/types";
import SignalCard from "@/components/SignalCard";
import SentimentBadge from "@/components/SentimentBadge";

export default function Alerts() {
  const [symbol, setSymbol] = useState("");
  const [signals, setSignals] = useState<Signal[]>([]);
  const [summary, setSummary] = useState<SentimentSummary | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleLookup = async () => {
    const sym = symbol.trim().toUpperCase();
    if (!sym) return;
    setBusy(true);
    setError(null);
    setSummary(null);
    setSignals([]);
    try {
      const [sigRes, sum] = await Promise.all([
        getSignals({ symbol: sym }),
        getSentimentSummary(sym).catch(() => null),
      ]);
      setSignals(sigRes.items);
      setSummary(sum);
    } catch {
      setError("Failed to load data.");
    } finally {
      setBusy(false);
    }
  };

  const handleAnalyze = async () => {
    const sym = symbol.trim().toUpperCase();
    if (!sym) return;
    setBusy(true);
    setError(null);
    try {
      await analyzeSentiment(sym);
      const sum = await getSentimentSummary(sym);
      setSummary(sum);
    } catch {
      setError("Sentiment analysis failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <h1 className="text-xl font-semibold">Alerts & Analysis</h1>

      {/* Controls */}
      <div className="flex gap-2">
        <input
          type="text"
          value={symbol}
          onChange={(e) => setSymbol(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleLookup()}
          placeholder="Enter symbol…"
          className="flex-1 bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-green-500"
        />
        <button
          onClick={handleLookup}
          disabled={busy}
          className="bg-gray-700 hover:bg-gray-600 px-4 py-2 rounded text-sm font-medium transition-colors disabled:opacity-50"
        >
          Load
        </button>
        <button
          onClick={handleAnalyze}
          disabled={busy}
          className="bg-green-700 hover:bg-green-600 text-white px-4 py-2 rounded text-sm font-medium transition-colors disabled:opacity-50"
        >
          Analyze
        </button>
      </div>
      {error && <p className="text-red-400 text-sm">{error}</p>}

      {/* Sentiment summary */}
      {summary && (
        <div className="bg-gray-900 border border-gray-800 rounded-lg p-4">
          <h2 className="text-sm font-medium text-gray-400 mb-3">
            Sentiment Summary — {summary.symbol}
          </h2>
          <div className="flex items-center gap-4 flex-wrap">
            <SentimentBadge
              label={summary.mean_score >= 0.1 ? "positive" : summary.mean_score <= -0.1 ? "negative" : "neutral"}
              score={summary.mean_score}
            />
            <span className="text-sm text-gray-400">{summary.count} texts scored</span>
            <span className="text-xs text-green-400">+{summary.positive}</span>
            <span className="text-xs text-red-400">-{summary.negative}</span>
            <span className="text-xs text-gray-400">~{summary.neutral}</span>
          </div>
        </div>
      )}

      {/* Signals */}
      {signals.length > 0 && (
        <section>
          <h2 className="text-sm font-medium text-gray-400 mb-3">
            Signals — {symbol.toUpperCase()}
          </h2>
          <div className="grid sm:grid-cols-2 gap-3">
            {signals.map((s) => (
              <SignalCard key={s.id} signal={s} />
            ))}
          </div>
        </section>
      )}

      {signals.length === 0 && summary === null && !busy && symbol && (
        <p className="text-gray-500 text-sm">No data found. Try clicking Analyze.</p>
      )}
    </div>
  );
}
