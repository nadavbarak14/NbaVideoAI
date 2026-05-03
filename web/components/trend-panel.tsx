"use client";
import { Play } from "@/lib/state";
import { groupByGame, GameAgg } from "@/lib/trends";
import { useMemo, useState } from "react";

export function TrendPanel({ plays }: { plays: Play[] }) {
  const games = useMemo(() => groupByGame(plays), [plays]);
  const [hover, setHover] = useState<GameAgg | null>(null);

  if (games.length < 2) {
    return (
      <div className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
        Not enough games for a trend
      </div>
    );
  }

  const seasonPct =
    games.reduce((a, g) => a + g.made, 0) / games.reduce((a, g) => a + g.n, 0);
  const maxN = Math.max(...games.map((g) => g.n));
  const W = 320;
  const H = 100;
  const PAD_X = 4;
  const PAD_TOP = 8;
  const PAD_BOTTOM = 6;
  const innerH = H - PAD_TOP - PAD_BOTTOM;
  const barW = (W - PAD_X * 2) / games.length;
  const avgY = PAD_TOP + (1 - seasonPct) * innerH;

  return (
    <div className="flex flex-col gap-2.5">
      <div className="flex items-baseline justify-between">
        <div className="flex items-baseline gap-2">
          <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-muted-foreground">
            avg
          </span>
          <span className="font-display text-2xl font-extrabold leading-none tabular-nums text-foreground">
            {(seasonPct * 100).toFixed(1)}
            <span className="text-base text-muted-foreground">%</span>
          </span>
          <span className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
            · {games.length}g
          </span>
        </div>
        {hover && (
          <span className="font-mono text-[10px] tabular-nums text-foreground">
            {hover.date} · {hover.matchup}
          </span>
        )}
      </div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="w-full"
        preserveAspectRatio="none"
        onMouseLeave={() => setHover(null)}
      >
        {/* horizontal grid lines at 25/50/75% */}
        {[0.25, 0.5, 0.75].map((p) => (
          <line
            key={p}
            x1={PAD_X}
            x2={W - PAD_X}
            y1={PAD_TOP + (1 - p) * innerH}
            y2={PAD_TOP + (1 - p) * innerH}
            stroke="currentColor"
            strokeWidth="0.4"
            className="text-foreground/[0.06]"
          />
        ))}
        {/* season average dashed line */}
        <line
          x1={PAD_X}
          x2={W - PAD_X}
          y1={avgY}
          y2={avgY}
          stroke="var(--accent-warm)"
          strokeOpacity="0.75"
          strokeWidth="0.6"
          strokeDasharray="2.5,2"
        />
        {games.map((g, i) => {
          const x = PAD_X + i * barW;
          const h = g.pct * innerH;
          const y = PAD_TOP + innerH - h;
          const above = g.pct >= seasonPct;
          const opacity = 0.55 + 0.45 * (g.n / maxN);
          const fill = above ? "var(--positive)" : "var(--negative)";
          return (
            <rect
              key={g.game_id}
              x={x + 0.4}
              y={y}
              width={Math.max(barW - 0.8, 1)}
              height={Math.max(h, 1)}
              rx={0.5}
              fill={fill}
              opacity={opacity}
              onMouseEnter={() => setHover(g)}
            >
              <title>
                {g.date} {g.matchup} · {g.made}/{g.n} ({(g.pct * 100).toFixed(1)}%)
              </title>
            </rect>
          );
        })}
      </svg>
      <div className="flex items-center justify-between font-mono text-[9px] uppercase tracking-wider text-muted-foreground">
        <span>{games[0].date}</span>
        {hover ? (
          <span className="font-mono text-[11px] tabular-nums text-foreground">
            {hover.made}/{hover.n} · {(hover.pct * 100).toFixed(1)}%
          </span>
        ) : (
          <span className="text-muted-foreground/60">hover bars</span>
        )}
        <span>{games[games.length - 1].date}</span>
      </div>
    </div>
  );
}
