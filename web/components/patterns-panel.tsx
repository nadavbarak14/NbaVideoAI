"use client";
import { Patterns, PatternBucket, PatternDimension } from "@/lib/state";
import { ActiveFilters } from "@/lib/patterns";

export function PatternsPanel({
  patterns,
  filters,
  onToggle,
  wide = false,
}: {
  patterns: Patterns | null;
  filters: ActiveFilters;
  onToggle: (key: string, value: string) => void;
  wide?: boolean;
}) {
  if (!patterns || !patterns.dimensions.length) return null;
  return (
    <div className={"grid gap-3 " + (wide ? "grid-cols-2 xl:grid-cols-3" : "grid-cols-1")}>
      {patterns.dimensions.map((d) => (
        <DimensionCard
          key={d.key}
          dim={d}
          activeValue={filters[d.key] ?? null}
          onToggle={onToggle}
        />
      ))}
    </div>
  );
}

function DimensionCard({
  dim,
  activeValue,
  onToggle,
}: {
  dim: PatternDimension;
  activeValue: string | null;
  onToggle: (key: string, value: string) => void;
}) {
  const max = Math.max(...dim.buckets.map((b) => b.n));
  const top = [...dim.buckets].sort((a, b) => b.lift_pp - a.lift_pp)[0];
  return (
    <div className="relative overflow-hidden rounded-md border border-border bg-surface/70 p-3.5">
      <div className="absolute left-0 top-0 h-full w-[2px] bg-accent-warm/40" />
      <div className="mb-3 flex items-baseline justify-between gap-2">
        <span className="font-display text-sm font-extrabold uppercase tracking-[0.1em] leading-none text-foreground">
          {dim.label}
        </span>
        {top && top.lift_pp > 5 && (
          <span className="font-mono text-[9px] uppercase tracking-wider text-positive">
            ↑ {top.value}
          </span>
        )}
      </div>
      <div className="flex flex-col gap-2">
        {dim.buckets.map((b) => (
          <BucketRow
            key={b.value}
            b={b}
            max={max}
            active={activeValue === b.value}
            onClick={() => onToggle(dim.key, b.value)}
          />
        ))}
      </div>
    </div>
  );
}

function BucketRow({
  b,
  max,
  active,
  onClick,
}: {
  b: PatternBucket;
  max: number;
  active: boolean;
  onClick: () => void;
}) {
  const widthPct = max > 0 ? (b.n / max) * 100 : 0;
  const liftColor =
    b.lift_pp > 5 ? "text-positive"
    : b.lift_pp < -5 ? "text-negative"
    : "text-muted-foreground";
  const barColor =
    b.lift_pp > 5 ? "bg-positive/30"
    : b.lift_pp < -5 ? "bg-negative/30"
    : "bg-foreground/15";
  const liftSign = b.lift_pp > 0 ? "+" : "";
  return (
    <button
      onClick={onClick}
      className={
        "group flex flex-col gap-1 rounded px-1.5 py-1 text-left transition-all " +
        (active
          ? "bg-accent-warm/15 ring-1 ring-accent-warm/50"
          : "hover:bg-foreground/[0.06]")
      }
    >
      <div className="flex items-baseline justify-between gap-2">
        <span className="truncate font-mono text-[12px] text-foreground" title={b.value}>
          {b.value}
        </span>
        <span className="shrink-0 font-mono text-[12px] tabular-nums text-foreground">
          {b.pct}
        </span>
      </div>
      <div className="flex items-center gap-2">
        <div className="relative h-1.5 flex-1 overflow-hidden rounded-full bg-foreground/[0.07]">
          <div
            className={"absolute inset-y-0 left-0 rounded-full transition-all " + barColor}
            style={{ width: `${widthPct}%` }}
          />
        </div>
        <span className="shrink-0 font-mono text-[10px] tabular-nums text-muted-foreground/80">
          {b.made}/{b.n}
        </span>
        <span className={"w-10 shrink-0 text-right font-mono text-[10px] tabular-nums " + liftColor}>
          {liftSign}{b.lift_pp.toFixed(1)}
        </span>
      </div>
    </button>
  );
}
