import { Patterns } from "@/lib/state";

const MIN_LIFT_GAP_PP = 8;
const SMALL_SAMPLE_N = 6;

function signed(n: number): string {
  return n >= 0 ? `+${n.toFixed(1)}` : n.toFixed(1);
}

export function generateInsights(patterns: Patterns | null): string[] {
  if (!patterns) return [];
  const out: string[] = [];

  out.push(
    `Baseline: ${patterns.overall.made}-of-${patterns.overall.n} (${patterns.overall.pct}) FG on this set.`
  );

  for (const d of patterns.dimensions.slice(0, 5)) {
    if (d.buckets.length < 2) continue;
    const byLift = [...d.buckets].sort((a, b) => b.lift_pp - a.lift_pp);
    const best = byLift[0];
    const worst = byLift[byLift.length - 1];
    if (best.lift_pp - worst.lift_pp < MIN_LIFT_GAP_PP) continue;

    let line: string;
    switch (d.key) {
      case "shot_zone":
        line = `Strongest from ${best.value} (${best.pct}, ${signed(best.lift_pp)}pp); weakest from ${worst.value} (${worst.pct}).`;
        break;
      case "shot_area":
        line = `Side split: ${best.value} ${best.pct} (${signed(best.lift_pp)}pp) vs ${worst.value} ${worst.pct} (${signed(worst.lift_pp)}pp).`;
        break;
      case "distance":
        line = `Sweet spot at ${best.value} (${best.pct}); drops to ${worst.pct} from ${worst.value}.`;
        break;
      case "period":
        line = `${best.value} is hot (${best.pct} on ${best.n}, ${signed(best.lift_pp)}pp); ${worst.value} is cold (${worst.pct}).`;
        break;
      case "situation":
        line = `Game state: ${best.value} ${best.pct} (${signed(best.lift_pp)}pp) vs ${worst.value} ${worst.pct} (${signed(worst.lift_pp)}pp).`;
        break;
      case "clutch":
        line = `Clutch: ${best.value} ${best.pct} vs ${worst.value} ${worst.pct}.`;
        break;
      case "month":
        line = `Recency trend: ${best.value} ${best.pct} vs ${worst.value} ${worst.pct}.`;
        break;
      case "season_type":
        line = `Reg/Playoffs: ${best.value} ${best.pct} vs ${worst.value} ${worst.pct}.`;
        break;
      default:
        line = `${d.label}: ${best.value} ${best.pct} vs ${worst.value} ${worst.pct}.`;
    }
    if (best.n < SMALL_SAMPLE_N || worst.n < SMALL_SAMPLE_N) {
      line += ` Small sample — directional only.`;
    }
    out.push(line);
  }

  const a = patterns.composition?.assisted_of_makes;
  if (a && a.of > 0) {
    const pct = parseFloat(a.pct);
    const tag = pct < 35 ? "self-creator" : pct > 65 ? "set-up shooter" : "balanced creation";
    out.push(`Setup: ${a.n}/${a.of} makes assisted (${a.pct}) — ${tag}.`);
  }

  return out;
}
