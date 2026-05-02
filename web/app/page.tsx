"use client";
import { useStateStream } from "@/lib/use-state-stream";
import { EmptyState } from "@/components/empty-state";
import { StatPanel } from "@/components/stat-panel";
import { PlayGrid } from "@/components/play-grid";
import { FilterChips } from "@/components/filter-chips";
import { SplitView } from "@/components/split-view";

export default function Page() {
  const state = useStateStream();
  if (state.view === "empty") return <EmptyState />;

  return (
    <div className="flex h-screen flex-col">
      <header className="flex items-center justify-between gap-4 border-b border-border px-6 py-3">
        <h1 className="font-mono text-sm">{state.title}</h1>
        <FilterChips filters={state.filters} />
      </header>
      <main className="flex-1 overflow-hidden">
        {state.view === "plays" ? (
          <div className="grid h-full grid-cols-[28%_1fr]">
            <StatPanel answer={state.answer} />
            <div className="overflow-auto">
              <PlayGrid plays={state.plays} initialHighlighted={state.highlighted} />
            </div>
          </div>
        ) : (
          <SplitView panels={state.panels} />
        )}
      </main>
    </div>
  );
}
