import { useEffect, useState } from "react";
import { addToWatchlist, detectSignals, getWatchlist, removeFromWatchlist } from "@/api/client";
import type { WatchlistEntry } from "@/api/types";

export default function Watchlist() {
  const [entries, setEntries] = useState<WatchlistEntry[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => getWatchlist().then(setEntries);

  useEffect(() => { load(); }, []);

  const handleAdd = async () => {
    const symbol = input.trim().toUpperCase();
    if (!symbol) return;
    setError(null);
    try {
      await addToWatchlist(symbol);
      setInput("");
      await load();
    } catch (e: unknown) {
      const msg = (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setError(msg ?? "Failed to add symbol.");
    }
  };

  const handleRemove = async (symbol: string) => {
    setBusy(symbol);
    await removeFromWatchlist(symbol).finally(() => setBusy(null));
    await load();
  };

  const handleDetect = async (symbol: string) => {
    setBusy(symbol);
    await detectSignals(symbol).finally(() => setBusy(null));
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-xl font-semibold">Watchlist</h1>

      {/* Add symbol */}
      <div className="flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleAdd()}
          placeholder="Ticker symbol (e.g. AAPL)"
          className="flex-1 bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-green-500"
        />
        <button
          onClick={handleAdd}
          className="bg-green-700 hover:bg-green-600 text-white px-4 py-2 rounded text-sm font-medium transition-colors"
        >
          Add
        </button>
      </div>
      {error && <p className="text-red-400 text-sm">{error}</p>}

      {/* Entries */}
      {entries.length === 0 ? (
        <p className="text-gray-500 text-sm">Your watchlist is empty.</p>
      ) : (
        <div className="space-y-2">
          {entries.map((e) => (
            <div
              key={e.id}
              className="bg-gray-900 border border-gray-800 rounded-lg px-4 py-3 flex items-center justify-between"
            >
              <span className="font-medium">{e.symbol}</span>
              <div className="flex gap-2">
                <button
                  onClick={() => handleDetect(e.symbol)}
                  disabled={busy === e.symbol}
                  className="text-xs bg-gray-700 hover:bg-gray-600 px-3 py-1 rounded transition-colors disabled:opacity-50"
                >
                  Detect
                </button>
                <button
                  onClick={() => handleRemove(e.symbol)}
                  disabled={busy === e.symbol}
                  className="text-xs bg-red-900 hover:bg-red-800 text-red-300 px-3 py-1 rounded transition-colors disabled:opacity-50"
                >
                  Remove
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
