"use client";
import { Play } from "@/lib/state";
import { PlayCard } from "./play-card";
import { useState, useEffect } from "react";

export function PlayGrid({
  plays,
  initialHighlighted,
}: {
  plays: Play[];
  initialHighlighted: number | null;
}) {
  const [highlighted, setHighlighted] = useState<number | null>(
    initialHighlighted
  );
  useEffect(() => {
    setHighlighted(initialHighlighted ?? plays[0]?.event_id ?? null);
  }, [initialHighlighted, plays]);
  if (!plays.length)
    return (
      <div className="flex h-full items-center justify-center p-12 text-sm text-muted-foreground">
        No plays match these filters.
      </div>
    );
  return (
    <div className="grid grid-cols-2 gap-3 overflow-auto p-6 lg:grid-cols-3">
      {plays.map((p) => (
        <PlayCard
          key={`${p.game_id}-${p.event_id}`}
          play={p}
          highlighted={highlighted === p.event_id}
          onSelect={() => setHighlighted(p.event_id)}
        />
      ))}
    </div>
  );
}
