import type { Signal } from "@/api/types";

const TYPE_LABELS: Record<Signal["signal_type"], string> = {
  volume_spike: "Volume Spike",
  gap_up: "Gap Up",
  gap_down: "Gap Down",
};

const TYPE_COLORS: Record<Signal["signal_type"], string> = {
  volume_spike: "bg-yellow-900 text-yellow-300 border-yellow-700",
  gap_up: "bg-green-900 text-green-300 border-green-700",
  gap_down: "bg-red-900 text-red-300 border-red-700",
};

interface Props {
  signal: Signal;
}

export default function SignalCard({ signal }: Props) {
  const colorClass = TYPE_COLORS[signal.signal_type];
  const label = TYPE_LABELS[signal.signal_type];
  const date = new Date(signal.date).toLocaleDateString();

  return (
    <div className={`rounded-lg border p-4 ${colorClass}`}>
      <div className="flex items-center justify-between mb-1">
        <span className="font-bold text-lg">{signal.symbol}</span>
        <span className="text-xs opacity-70">{date}</span>
      </div>
      <div className="text-sm font-medium">{label}</div>
      <div className="text-xs mt-1 opacity-80">
        Value: {signal.value.toFixed(2)} &nbsp;|&nbsp; Threshold: {signal.threshold.toFixed(2)}
      </div>
    </div>
  );
}
