export type Play = {
  game_id: string;
  event_id: number;
  description: string;
  game_date: string;
  home: string;
  away: string;
  period: number | null;
  clock: string;
  video_url: string;
  thumb_url: string;
  shot_made?: boolean | null;
  shot_distance?: number | null;
  shot_zone?: string | null;
  shot_area?: "Left" | "Center" | "Right" | null;
  assisted?: boolean | null;
  blocked?: boolean | null;
  season_type?: string | null;
  score_diff?: number | null;
  clutch?: boolean | null;
};

export type AutoStats = {
  count: number;
  attempts?: number;
  made?: number;
  pct?: string;
  headline: string;
};

export type PatternBucket = {
  value: string;
  n: number;
  made: number;
  pct: string;
  lift_pp: number;
};

export type PatternDimension = {
  key: string;
  label: string;
  buckets: PatternBucket[];
  score: number;
};

export type Subject = {
  player_id?: number | null;
  player_name?: string | null;
  team_id?: number | null;
  team?: string | null;
  vs_team_id?: number | null;
  vs_team?: string | null;
};

export type Patterns = {
  overall: { n: number; made: number; pct: string };
  dimensions: PatternDimension[];
  composition?: {
    assisted_of_makes: { n: number; of: number; pct: string };
  };
};

export type Panel = {
  label: string;
  answer: AutoStats;
  plays: Play[];
};

export type State =
  | {
      view: "plays";
      title: string;
      filters: Record<string, unknown>;
      answer: AutoStats;
      patterns: Patterns | null;
      analyst_notes?: string | null;
      subject?: Subject | null;
      plays: Play[];
      highlighted: number | null;
    }
  | {
      view: "split";
      title: string;
      filters: Record<string, unknown>;
      panels: [Panel, Panel];
    }
  | { view: "empty" };

export const EMPTY_STATE: State = { view: "empty" };
