type Label = "positive" | "negative" | "neutral";

const COLORS: Record<Label, string> = {
  positive: "bg-green-800 text-green-200",
  negative: "bg-red-800 text-red-200",
  neutral: "bg-gray-700 text-gray-300",
};

interface Props {
  label: Label;
  score?: number;
}

export default function SentimentBadge({ label, score }: Props) {
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium ${COLORS[label]}`}
    >
      {label.charAt(0).toUpperCase() + label.slice(1)}
      {score !== undefined && (
        <span className="opacity-70">({score >= 0 ? "+" : ""}{score.toFixed(2)})</span>
      )}
    </span>
  );
}
