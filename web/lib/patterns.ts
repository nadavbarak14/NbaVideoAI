import { Play, Patterns, PatternBucket, PatternDimension } from "@/lib/state";

const MIN_BUCKET_N = 4;

function distanceBucket(d: number | null | undefined): string | null {
  if (d == null) return null;
  if (d <= 4) return "0-4 ft";
  if (d <= 9) return "5-9 ft";
  if (d <= 13) return "10-13 ft";
  if (d <= 18) return "14-18 ft";
  if (d <= 22) return "19-22 ft";
  if (d <= 26) return "23-26 ft";
  return "27+ ft";
}

function periodLabel(p: number | null | undefined): string | null {
  if (p == null) return null;
  if (p <= 4) return `Q${p}`;
  return "OT";
}

function situationLabel(diff: number | null | undefined): string | null {
  if (diff == null) return null;
  if (diff > 0) return "Leading";
  if (diff < 0) return "Trailing";
  return "Tied";
}

function clutchLabel(c: boolean | null | undefined): string | null {
  if (c === true) return "Clutch";
  if (c === false) return "Non-clutch";
  return null;
}

function monthOf(date?: string | null): string | null {
  if (!date || date.length < 7) return null;
  return date.slice(0, 7);
}

export const DIM_LABELS: Record<string, string> = {
  shot_zone: "Zone",
  shot_area: "Side",
  distance: "Distance",
  period: "Quarter",
  situation: "Game State",
  clutch: "Clutch Time",
  season_type: "Reg/Playoffs",
  month: "Month",
};

const DIMS: { key: string; label: string }[] = [
  { key: "shot_zone", label: "Zone" },
  { key: "shot_area", label: "Side" },
  { key: "distance", label: "Distance" },
  { key: "period", label: "Quarter" },
  { key: "situation", label: "Game State" },
  { key: "clutch", label: "Clutch Time" },
  { key: "season_type", label: "Reg/Playoffs" },
  { key: "month", label: "Month" },
];

const BUCKET_ORDER: Record<string, string[]> = {
  distance: ["0-4 ft", "5-9 ft", "10-13 ft", "14-18 ft", "19-22 ft", "23-26 ft", "27+ ft"],
  period: ["Q1", "Q2", "Q3", "Q4", "OT"],
  situation: ["Leading", "Tied", "Trailing"],
  clutch: ["Non-clutch", "Clutch"],
  shot_area: ["Left", "Center", "Right"],
  shot_zone: [
    "Restricted Area",
    "In The Paint (Non-RA)",
    "Mid-Range",
    "Left Corner 3",
    "Right Corner 3",
    "Above the Break 3",
  ],
};

export function bucketValueFor(p: Play, key: string): string | null {
  switch (key) {
    case "shot_zone": return p.shot_zone ?? null;
    case "shot_area": return p.shot_area ?? null;
    case "distance":  return distanceBucket(p.shot_distance);
    case "period":    return periodLabel(p.period);
    case "situation": return situationLabel(p.score_diff);
    case "clutch":    return clutchLabel(p.clutch);
    case "season_type": return p.season_type ?? null;
    case "month":     return monthOf(p.game_date);
    default: return null;
  }
}

export function computePatterns(plays: Play[], minN: number = MIN_BUCKET_N): Patterns | null {
  const shots = plays.filter(
    (p) => p.shot_distance != null || p.shot_made != null
  );
  if (shots.length < minN * 2) return null;

  const nTotal = shots.length;
  const madeTotal = shots.filter((p) => p.shot_made === true).length;
  const basePct = nTotal > 0 ? madeTotal / nTotal : 0;

  const dimsOut: PatternDimension[] = [];
  for (const { key, label } of DIMS) {
    const buckets = new Map<string, { n: number; made: number }>();
    for (const p of shots) {
      const v = bucketValueFor(p, key);
      if (v == null) continue;
      const cur = buckets.get(v) ?? { n: 0, made: 0 };
      cur.n += 1;
      if (p.shot_made === true) cur.made += 1;
      buckets.set(v, cur);
    }
    const eligible = [...buckets.entries()].filter(([, d]) => d.n >= minN);
    if (eligible.length < 2) continue;
    const out: PatternBucket[] = eligible.map(([v, d]) => {
      const pct = d.made / d.n;
      return {
        value: v,
        n: d.n,
        made: d.made,
        pct: `${(100 * pct).toFixed(1)}%`,
        lift_pp: Math.round(100 * (pct - basePct) * 10) / 10,
      };
    });
    const order = BUCKET_ORDER[key];
    if (order) {
      out.sort((a, b) => {
        const ai = order.indexOf(a.value);
        const bi = order.indexOf(b.value);
        return (ai === -1 ? 999 : ai) - (bi === -1 ? 999 : bi);
      });
    } else {
      out.sort((a, b) => b.n - a.n);
    }
    const score = Math.max(...out.map((b) => Math.abs(b.lift_pp) * Math.sqrt(b.n))) / 100;
    dimsOut.push({ key, label, buckets: out, score: Math.round(score * 1000) / 1000 });
  }
  dimsOut.sort((a, b) => b.score - a.score);

  const assistedMakes = shots.filter((p) => p.shot_made === true && p.assisted === true).length;
  const composition = {
    assisted_of_makes: {
      n: assistedMakes,
      of: madeTotal,
      pct: madeTotal > 0 ? `${((100 * assistedMakes) / madeTotal).toFixed(1)}%` : "—",
    },
  };

  return {
    overall: {
      n: nTotal,
      made: madeTotal,
      pct: `${(100 * basePct).toFixed(1)}%`,
    },
    dimensions: dimsOut,
    composition,
  };
}

export type ActiveFilters = Record<string, string>;

export function applyFilters(plays: Play[], filters: ActiveFilters): Play[] {
  const keys = Object.keys(filters);
  if (keys.length === 0) return plays;
  return plays.filter((p) =>
    keys.every((k) => bucketValueFor(p, k) === filters[k])
  );
}

export function computeHeadline(plays: Play[]): string {
  const shots = plays.filter((p) => p.shot_distance != null || p.shot_made != null);
  if (shots.length === 0) return `${plays.length} plays`;
  const made = shots.filter((p) => p.shot_made === true).length;
  const pct = shots.length > 0 ? (100 * made) / shots.length : 0;
  return `${made}-of-${shots.length} (${pct.toFixed(1)}%) FG`;
}
