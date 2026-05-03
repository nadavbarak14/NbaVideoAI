const HIDE = new Set(["limit", "order", "season", "season_type", "split_by"]);

export function FilterChips({ filters }: { filters: Record<string, unknown> }) {
  const entries = Object.entries(filters).filter(
    ([k, v]) => !HIDE.has(k) && v !== null && v !== undefined && v !== ""
  );
  if (!entries.length) return null;
  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {entries.map(([k, v]) => (
        <span
          key={k}
          className="inline-flex items-center gap-1.5 rounded-sm border border-border bg-surface/60 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-foreground"
        >
          <span className="text-muted-foreground">{k}</span>
          <span className="text-foreground/30">·</span>
          <span>{Array.isArray(v) ? v.join(", ") : String(v)}</span>
        </span>
      ))}
    </div>
  );
}
