"use client";
import { ActiveFilters } from "@/lib/patterns";
import { DIM_LABELS } from "@/lib/patterns";

export function ActiveFilterBar({
  filters,
  onRemove,
  onClear,
  resultCount,
  resultHeadline,
}: {
  filters: ActiveFilters;
  onRemove: (key: string) => void;
  onClear: () => void;
  resultCount: number;
  resultHeadline: string;
}) {
  const entries = Object.entries(filters);
  if (entries.length === 0) return null;
  return (
    <div className="flex flex-wrap items-center gap-2 border-b border-border bg-accent-warm/[0.06] px-6 py-2.5">
      <span className="font-mono text-[9px] uppercase tracking-[0.2em] text-accent-warm">
        ◆ drill
      </span>
      {entries.map(([k, v]) => (
        <button
          key={k}
          onClick={() => onRemove(k)}
          className="group inline-flex items-center gap-1.5 rounded border border-accent-warm/40 bg-surface/80 px-2.5 py-0.5 font-mono text-[11px] text-foreground transition-colors hover:border-negative/50 hover:bg-negative/10 hover:text-negative"
          title="Remove filter"
        >
          <span className="text-muted-foreground group-hover:text-negative/70">
            {DIM_LABELS[k] ?? k}
          </span>
          <span className="text-foreground/60">:</span>
          <span>{v}</span>
          <span className="ml-1 text-muted-foreground group-hover:text-negative">×</span>
        </button>
      ))}
      <span className="ml-1 font-mono text-[11px] tabular-nums text-muted-foreground">
        → <span className="text-foreground">{resultHeadline}</span> · {resultCount} plays
      </span>
      <button
        onClick={onClear}
        className="ml-auto font-mono text-[10px] uppercase tracking-wider text-muted-foreground transition-colors hover:text-foreground"
      >
        clear all
      </button>
    </div>
  );
}
