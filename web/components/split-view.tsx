"use client";
import { Panel } from "@/lib/state";
import { StatPanel } from "./stat-panel";
import { PlayGrid } from "./play-grid";
import { useState } from "react";

export function SplitView({ panels }: { panels: [Panel, Panel] }) {
  const [selectedA, setSelectedA] = useState<number | null>(panels[0].plays[0]?.event_id ?? null);
  const [selectedB, setSelectedB] = useState<number | null>(panels[1].plays[0]?.event_id ?? null);
  const sels: [number | null, number | null] = [selectedA, selectedB];
  const setters = [setSelectedA, setSelectedB];
  return (
    <div className="grid h-full grid-cols-2 divide-x divide-border">
      {panels.map((p, i) => (
        <div key={p.label} className="flex flex-col">
          <StatPanel answer={p.answer} label={p.label} />
          <div className="flex-1 overflow-auto">
            <PlayGrid
              plays={p.plays}
              selectedEventId={sels[i]}
              onSelect={(pl) => setters[i](pl.event_id)}
            />
          </div>
        </div>
      ))}
    </div>
  );
}
