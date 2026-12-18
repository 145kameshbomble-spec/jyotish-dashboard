type Props = {
  chart: any;
  style: "north" | "south";
};

export function ChartGrid({ chart, style }: Props) {
  const planets = chart?.planets || {};
  const entries = Object.entries(planets).map(([name, sign]: [string, any]) => `${name.slice(0, 2)}:${sign}`).join(" | ");

  if (style === "south") {
    return (
      <div className="grid grid-cols-4 aspect-square max-w-[620px] border border-violet-400/30 bg-slate-950">
        {Array.from({ length: 12 }).map((_, i) => (
          <div key={i} className="border border-violet-400/20 p-2 text-[10px] sm:text-xs">
            <div className="text-violet-300">{i + 1}</div>
            <div className="mt-1 text-slate-300">{entries.slice(0, 38)}</div>
          </div>
        ))}
      </div>
    );
  }

  return (
    <svg viewBox="0 0 600 600" className="w-full max-w-[620px] rounded-xl border border-violet-400/30 bg-slate-950">
      <rect x="0" y="0" width="600" height="600" fill="#090e1d" />
      <line x1="0" y1="0" x2="600" y2="600" stroke="#8b5cf6" strokeOpacity=".55" />
      <line x1="600" y1="0" x2="0" y2="600" stroke="#8b5cf6" strokeOpacity=".55" />
      <rect x="150" y="150" width="300" height="300" fill="#111827" stroke="#8b5cf6" />
      {Array.from({ length: 12 }).map((_, i) => (
        <text key={i} x={i % 4 === 0 ? 45 : i % 4 === 3 ? 510 : 300} y={i < 4 ? 75 + i * 120 : i < 8 ? 520 : 300} fill="#c4b5fd" fontSize="18" textAnchor="middle">
          {i + 1}
        </text>
      ))}
      <text x="300" y="315" textAnchor="middle" fill="#e2e8f0" fontSize="15">
        {entries.slice(0, 70)}
      </text>
    </svg>
  );
}
