import { Panel } from "@/lib/state";
import { StatPanel } from "./stat-panel";
import { PlayGrid } from "./play-grid";

export function SplitView({ panels }: { panels: [Panel, Panel] }) {
  return (
    <div className="grid h-full grid-cols-2 divide-x divide-border">
      {panels.map((p) => (
        <div key={p.label} className="flex flex-col">
          <StatPanel answer={p.answer} label={p.label} />
          <div className="flex-1 overflow-auto">
            <PlayGrid plays={p.plays} initialHighlighted={p.plays[0]?.event_id ?? null} />
          </div>
        </div>
      ))}
    </div>
  );
}
