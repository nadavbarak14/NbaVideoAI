"use client";
import { Play } from "@/lib/state";
import { useEffect, useRef, useState } from "react";

const PAGE = 30;

export function PlayGrid({
  plays,
  selectedEventId,
  onSelect,
}: {
  plays: Play[];
  selectedEventId: number | null;
  onSelect: (p: Play) => void;
}) {
  const [visible, setVisible] = useState(PAGE);
  const sentinelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setVisible(PAGE);
  }, [plays]);

  useEffect(() => {
    const el = sentinelRef.current;
    if (!el) return;
    const obs = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) {
          setVisible((v) => Math.min(v + PAGE, plays.length));
        }
      },
      { rootMargin: "200px" }
    );
    obs.observe(el);
    return () => obs.disconnect();
  }, [plays.length]);

  if (!plays.length)
    return (
      <div className="flex h-full items-center justify-center p-12 text-center font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
        No plays match these filters
      </div>
    );

  return (
    <div className="h-full overflow-auto">
      {plays.slice(0, visible).map((p, i) => (
        <PlaylistRow
          key={`${p.game_id}-${p.event_id}`}
          play={p}
          index={i}
          selected={selectedEventId === p.event_id}
          onSelect={() => onSelect(p)}
        />
      ))}
      {visible < plays.length && (
        <div
          ref={sentinelRef}
          className="flex items-center justify-center p-3 font-mono text-[10px] uppercase tracking-wider text-muted-foreground"
        >
          Loading {Math.min(PAGE, plays.length - visible)} more
        </div>
      )}
    </div>
  );
}

function PlaylistRow({
  play,
  index,
  selected,
  onSelect,
}: {
  play: Play;
  index: number;
  selected: boolean;
  onSelect: () => void;
}) {
  const made = play.shot_made === true;
  const missed = play.shot_made === false;
  return (
    <button
      onClick={onSelect}
      className={
        "group relative flex w-full items-center gap-3 border-b border-border/40 px-3 py-2.5 text-left transition-all " +
        (selected
          ? "bg-accent-warm/10"
          : "hover:bg-foreground/[0.04]")
      }
    >
      {selected && (
        <span className="absolute inset-y-0 left-0 w-[2px] bg-accent-warm" />
      )}
      <span className="w-7 shrink-0 text-center font-mono text-[10px] tabular-nums text-muted-foreground">
        {selected ? (
          <span className="text-accent-warm">▶</span>
        ) : (
          <span>{(index + 1).toString().padStart(2, "0")}</span>
        )}
      </span>
      <div className="relative h-10 w-16 shrink-0 overflow-hidden rounded-sm border border-border bg-black">
        {play.thumb_url ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={play.thumb_url}
            alt=""
            referrerPolicy="no-referrer"
            className="h-full w-full object-cover opacity-90 transition-opacity group-hover:opacity-100"
            loading="lazy"
          />
        ) : null}
        {made && (
          <span className="absolute bottom-0 right-0 bg-positive/85 px-[3px] py-px font-mono text-[8px] font-bold uppercase leading-none text-background">
            ●
          </span>
        )}
        {missed && (
          <span className="absolute bottom-0 right-0 bg-negative/85 px-[3px] py-px font-mono text-[8px] font-bold uppercase leading-none text-background">
            ○
          </span>
        )}
      </div>
      <div className="flex min-w-0 flex-1 flex-col gap-0.5">
        <div className="truncate font-sans text-[13px] text-foreground">{play.description}</div>
        <div className="flex items-center gap-1.5 truncate font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
          <span>{play.game_date}</span>
          <span className="text-foreground/30">·</span>
          <span>{play.away}@{play.home}</span>
          <span className="text-foreground/30">·</span>
          <span>Q{play.period}</span>
          {play.shot_distance != null && (
            <>
              <span className="text-foreground/30">·</span>
              <span className="tabular-nums">{play.shot_distance}ft</span>
            </>
          )}
          {play.season_type && play.season_type !== "Regular Season" && (
            <span className="rounded border border-accent-warm/40 bg-accent-warm/10 px-1 py-px text-[9px] tracking-widest text-accent-warm">
              {play.season_type === "Playoffs" ? "PO" : play.season_type === "Play In" ? "PI" : play.season_type}
            </span>
          )}
        </div>
      </div>
    </button>
  );
}
