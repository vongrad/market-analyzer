import { useEffect, useState } from "react";
import { getEarnings, refreshEarnings } from "@/api/client";
import type { EarningsEvent } from "@/api/types";

export default function Earnings() {
  const [events, setEvents] = useState<EarningsEvent[]>([]);
  const [symbol, setSymbol] = useState("");
  const [busy, setBusy] = useState(false);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);

  const load = (p = page) =>
    getEarnings({ page: p }).then((res) => {
      setEvents(res.items);
      setTotal(res.total);
    });

  useEffect(() => { load(); }, [page]);

  const handleRefresh = async () => {
    const sym = symbol.trim().toUpperCase();
    if (!sym) return;
    setBusy(true);
    await refreshEarnings(sym).finally(() => setBusy(false));
    await load(1);
    setPage(1);
  };

  const surpriseColor = (pct: number | null) => {
    if (pct === null) return "text-gray-400";
    if (pct > 0) return "text-green-400";
    if (pct < 0) return "text-red-400";
    return "text-gray-400";
  };

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">Earnings</h1>

      {/* Refresh control */}
      <div className="flex gap-2 max-w-sm">
        <input
          type="text"
          value={symbol}
          onChange={(e) => setSymbol(e.target.value)}
          placeholder="Symbol to refresh"
          className="flex-1 bg-gray-800 border border-gray-700 rounded px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-green-500"
        />
        <button
          onClick={handleRefresh}
          disabled={busy}
          className="bg-green-700 hover:bg-green-600 text-white px-4 py-2 rounded text-sm font-medium transition-colors disabled:opacity-50"
        >
          {busy ? "Loading…" : "Refresh"}
        </button>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-gray-400 border-b border-gray-800">
              <th className="pb-2 pr-4">Symbol</th>
              <th className="pb-2 pr-4">Report Date</th>
              <th className="pb-2 pr-4">Quarter</th>
              <th className="pb-2 pr-4 text-right">Est. EPS</th>
              <th className="pb-2 pr-4 text-right">Act. EPS</th>
              <th className="pb-2 text-right">Surprise</th>
            </tr>
          </thead>
          <tbody>
            {events.map((e) => (
              <tr key={e.id} className="border-b border-gray-900 hover:bg-gray-900/50">
                <td className="py-2 pr-4 font-medium">{e.symbol}</td>
                <td className="py-2 pr-4 text-gray-300">
                  {new Date(e.report_date).toLocaleDateString()}
                </td>
                <td className="py-2 pr-4 text-gray-400">{e.fiscal_quarter ?? "—"}</td>
                <td className="py-2 pr-4 text-right text-gray-300">
                  {e.eps_estimate?.toFixed(2) ?? "—"}
                </td>
                <td className="py-2 pr-4 text-right text-gray-300">
                  {e.eps_actual?.toFixed(2) ?? "—"}
                </td>
                <td className={`py-2 text-right font-medium ${surpriseColor(e.surprise_pct)}`}>
                  {e.surprise_pct != null ? `${e.surprise_pct > 0 ? "+" : ""}${e.surprise_pct.toFixed(1)}%` : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {events.length === 0 && (
          <p className="text-gray-500 text-sm py-6 text-center">
            No earnings data yet. Refresh a symbol to populate.
          </p>
        )}
      </div>

      {/* Pagination */}
      {total > 50 && (
        <div className="flex gap-2 justify-center">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-3 py-1 bg-gray-800 rounded text-sm disabled:opacity-40"
          >
            Prev
          </button>
          <span className="px-3 py-1 text-sm text-gray-400">Page {page}</span>
          <button
            onClick={() => setPage((p) => p + 1)}
            disabled={page * 50 >= total}
            className="px-3 py-1 bg-gray-800 rounded text-sm disabled:opacity-40"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
