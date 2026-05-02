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
};

export type AutoStats = {
  count: number;
  attempts?: number;
  made?: number;
  pct?: string;
  headline: string;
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
