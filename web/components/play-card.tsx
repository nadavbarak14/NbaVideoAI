"use client";
import { Play } from "@/lib/state";
import { useRef, useEffect } from "react";

export function PlayCard({
  play,
  highlighted,
  onSelect,
}: {
  play: Play;
  highlighted: boolean;
  onSelect: () => void;
}) {
  const ref = useRef<HTMLVideoElement>(null);
  useEffect(() => {
    const v = ref.current;
    if (!v) return;
    if (highlighted) v.play().catch(() => {});
    else v.pause();
  }, [highlighted]);
  return (
    <button
      onClick={onSelect}
      className={
        "group relative flex flex-col overflow-hidden rounded-md border text-left transition-all " +
        (highlighted
          ? "border-foreground/40 ring-2 ring-foreground/30"
          : "border-border hover:border-foreground/20")
      }
    >
      <video
        ref={ref}
        src={play.video_url}
        muted
        loop
        playsInline
        preload="metadata"
        className="aspect-video w-full bg-black object-cover"
      />
      <div className="flex flex-col gap-1 p-3 text-xs">
        <div className="line-clamp-2 text-foreground">{play.description}</div>
        <div className="flex items-center gap-2 font-mono text-muted-foreground">
          <span>{play.game_date}</span>
          <span>·</span>
          <span>{play.away} @ {play.home}</span>
          <span>·</span>
          <span>Q{play.period} {play.clock}</span>
        </div>
      </div>
    </button>
  );
}
