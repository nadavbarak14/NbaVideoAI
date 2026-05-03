"use client";
import { useStateStream } from "@/lib/use-state-stream";
import { EmptyState } from "@/components/empty-state";
import { PlayGrid } from "@/components/play-grid";
import { PlayerPane } from "@/components/player-pane";
import { FilterChips } from "@/components/filter-chips";
import { SplitView } from "@/components/split-view";
import { ActiveFilterBar } from "@/components/active-filter-bar";
import { InsightsPane } from "@/components/insights-pane";
import { PlayerAvatar } from "@/components/player-avatar";
import { Play } from "@/lib/state";
import {
  ActiveFilters,
  applyFilters,
  computeHeadline,
  computePatterns,
} from "@/lib/patterns";
import { applyScope, groupByGame } from "@/lib/trends";
import { useEffect, useMemo, useState } from "react";

export default function Page() {
  const state = useStateStream();
  const [selected, setSelected] = useState<Play | null>(null);
  const [filters, setFilters] = useState<ActiveFilters>({});
  const [analysisExpanded, setAnalysisExpanded] = useState(false);
  const [scope, setScope] = useState<number | "all">("all");

  useEffect(() => {
    setFilters({});
    setScope("all");
  }, [state]);

  const allPlays = state.view === "plays" ? state.plays : [];
  const scopedPlays = useMemo(() => applyScope(allPlays, scope), [allPlays, scope]);
  const filteredPlays = useMemo(
    () => applyFilters(scopedPlays, filters),
    [scopedPlays, filters]
  );
  const livePatterns = useMemo(() => computePatterns(filteredPlays), [filteredPlays]);
  const liveHeadline = useMemo(() => computeHeadline(filteredPlays), [filteredPlays]);
  const totalGames = useMemo(() => groupByGame(allPlays).length, [allPlays]);

  useEffect(() => {
    if (state.view !== "plays") return;
    setSelected((cur) => {
      if (cur && filteredPlays.some((p) => p.event_id === cur.event_id)) return cur;
      return filteredPlays[0] ?? null;
    });
  }, [state, filteredPlays]);

  if (state.view === "empty") return <EmptyState />;
  if (state.view === "split")
    return (
      <div className="flex h-screen flex-col">
        <header className="flex items-center justify-between gap-4 border-b border-border px-6 py-3">
          <h1 className="font-mono text-sm">{state.title}</h1>
          <FilterChips filters={state.filters} />
        </header>
        <main className="flex-1 overflow-hidden">
          <SplitView panels={state.panels} />
        </main>
      </div>
    );

  const toggleFilter = (key: string, value: string) => {
    setFilters((cur) => {
      const next = { ...cur };
      if (next[key] === value) delete next[key];
      else next[key] = value;
      return next;
    });
  };
  const removeFilter = (key: string) => {
    setFilters((cur) => {
      const next = { ...cur };
      delete next[key];
      return next;
    });
  };

  const showingScope = scope === "all" ? `${totalGames} games` : `last ${scope} games`;
  const headline = Object.keys(filters).length > 0 ? liveHeadline : computeHeadline(scopedPlays);

  return (
    <div className="flex h-screen flex-col bg-background text-foreground">
      <header className="relative flex items-center justify-between gap-6 border-b border-border bg-surface/40 px-6 py-3 backdrop-blur-sm">
        <div className="flex items-center gap-4">
          <PlayerAvatar
            playerId={state.subject?.player_id ?? null}
            teamId={state.subject?.team_id ?? null}
            name={state.subject?.player_name ?? null}
            size={56}
          />
          <div className="flex flex-col gap-1">
            <span className="font-mono text-[9px] uppercase tracking-[0.22em] text-accent-warm">
              ◆ search
            </span>
            <div className="flex items-baseline gap-3">
              <h1 className="font-display text-3xl font-extrabold uppercase leading-none tracking-tight text-foreground">
                {state.title}
              </h1>
              <span className="font-display text-3xl font-extrabold leading-none tabular-nums text-accent-warm">
                {headline}
              </span>
              <span className="font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground">
                · {showingScope}
              </span>
            </div>
          </div>
        </div>
        <FilterChips filters={state.filters} />
        <div className="court-rule absolute inset-x-0 bottom-0" />
      </header>
      <ActiveFilterBar
        filters={filters}
        onRemove={removeFilter}
        onClear={() => setFilters({})}
        resultCount={filteredPlays.length}
        resultHeadline={liveHeadline}
      />
      <main
        className={
          "grid flex-1 overflow-hidden " +
          (analysisExpanded
            ? "grid-cols-[1fr_340px]"
            : "grid-cols-[380px_1fr_340px]")
        }
      >
        <aside className="flex min-h-0 flex-col border-r border-border">
          <InsightsPane
            patterns={livePatterns}
            filters={filters}
            onToggleFilter={toggleFilter}
            analystNotes={state.analyst_notes ?? null}
            expanded={analysisExpanded}
            onToggleExpanded={() => setAnalysisExpanded((v) => !v)}
            scope={scope}
            onScopeChange={setScope}
            totalGames={totalGames}
            scopedPlays={scopedPlays}
          />
        </aside>
        {!analysisExpanded && <PlayerPane play={selected} />}
        <aside className="flex min-h-0 flex-col border-l border-border bg-surface/30">
          <div className="relative flex items-center justify-between gap-2 border-b border-border bg-surface/60 px-4 py-2.5">
            <span className="font-display text-base font-extrabold uppercase tracking-[0.08em] text-foreground">
              Playlist
            </span>
            <span className="font-mono text-[11px] tabular-nums text-muted-foreground">
              {filteredPlays.length} {filteredPlays.length === 1 ? "play" : "plays"}
            </span>
            <div className="court-rule absolute inset-x-0 bottom-0 opacity-60" />
          </div>
          <div className="min-h-0 flex-1">
            <PlayGrid
              plays={filteredPlays}
              selectedEventId={selected?.event_id ?? null}
              onSelect={(p) => setSelected(p)}
            />
          </div>
        </aside>
      </main>
    </div>
  );
}
