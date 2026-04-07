import { useEffect, useState } from "react";
import { getSignals, getSentiment, getWatchlist } from "@/api/client";
import type { Signal, SentimentScore, WatchlistEntry } from "@/api/types";
import SignalCard from "@/components/SignalCard";
import SentimentBadge from "@/components/SentimentBadge";

export default function Dashboard() {
  const [watchlist, setWatchlist] = useState<WatchlistEntry[]>([]);
  const [signals, setSignals] = useState<Signal[]>([]);
  const [sentiment, setSentiment] = useState<SentimentScore[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      getWatchlist(),
      getSignals({ page: 1 }),
      getSentiment({ page: 1 }),
    ])
      .then(([wl, sig, sent]) => {
        setWatchlist(wl);
        setSignals(sig.items);
        setSentiment(sent.items);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-gray-400 py-12 text-center">Loading…</div>;
  }

  return (
    <div className="space-y-8">
      <h1 className="text-xl font-semibold">Dashboard</h1>

      {/* Summary strip */}
      <div className="grid grid-cols-3 gap-4">
        <StatCard label="Watching" value={watchlist.length} />
        <StatCard label="Active Signals" value={signals.length} />
        <StatCard label="Scored Texts" value={sentiment.length} />
      </div>

      {/* Recent signals */}
      <section>
        <h2 className="text-base font-medium text-gray-300 mb-3">Recent Signals</h2>
        {signals.length === 0 ? (
          <p className="text-gray-500 text-sm">No signals detected yet. Run detection per symbol.</p>
        ) : (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {signals.slice(0, 6).map((s) => (
              <SignalCard key={s.id} signal={s} />
            ))}
          </div>
        )}
      </section>

      {/* Recent sentiment */}
      <section>
        <h2 className="text-base font-medium text-gray-300 mb-3">Recent Sentiment</h2>
        {sentiment.length === 0 ? (
          <p className="text-gray-500 text-sm">No sentiment data yet. Trigger analysis per symbol.</p>
        ) : (
          <div className="space-y-2">
            {sentiment.slice(0, 8).map((s) => (
              <div key={s.id} className="bg-gray-900 rounded p-3 flex items-start gap-3">
                <SentimentBadge label={s.label} score={s.score} />
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-gray-200 truncate">{s.text}</p>
                  <p className="text-xs text-gray-500 mt-0.5">
                    {s.symbol} · {s.source}
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <div className="bg-gray-900 rounded-lg p-4 border border-gray-800">
      <div className="text-2xl font-bold">{value}</div>
      <div className="text-sm text-gray-400 mt-1">{label}</div>
    </div>
  );
}
