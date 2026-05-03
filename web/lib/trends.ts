import { Play } from "@/lib/state";

export type GameAgg = {
  game_id: string;
  date: string;
  matchup: string;
  n: number;
  made: number;
  pct: number;
};

export function groupByGame(plays: Play[]): GameAgg[] {
  const map = new Map<string, GameAgg>();
  for (const p of plays) {
    const cur = map.get(p.game_id) ?? {
      game_id: p.game_id,
      date: p.game_date,
      matchup: `${p.away}@${p.home}`,
      n: 0,
      made: 0,
      pct: 0,
    };
    cur.n += 1;
    if (p.shot_made === true) cur.made += 1;
    map.set(p.game_id, cur);
  }
  const games = [...map.values()];
  for (const g of games) g.pct = g.n > 0 ? g.made / g.n : 0;
  games.sort((a, b) => a.date.localeCompare(b.date));
  return games;
}

export function lastNGameIds(games: GameAgg[], n: number): Set<string> {
  if (n <= 0 || n >= games.length) return new Set(games.map((g) => g.game_id));
  return new Set(games.slice(-n).map((g) => g.game_id));
}

export function applyScope(plays: Play[], scope: number | "all"): Play[] {
  if (scope === "all") return plays;
  const games = groupByGame(plays);
  const ids = lastNGameIds(games, scope);
  return plays.filter((p) => ids.has(p.game_id));
}
