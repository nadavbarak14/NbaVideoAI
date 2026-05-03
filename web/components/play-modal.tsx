"use client";
import { Play } from "@/lib/state";
import { useEffect } from "react";

export function PlayModal({
  play,
  onClose,
}: {
  play: Play | null;
  onClose: () => void;
}) {
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") onClose();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  if (!play) return null;

  return (
    <div
      onClick={onClose}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/85 p-6"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="flex w-full max-w-5xl flex-col gap-4"
      >
        <video
          key={play.video_url}
          src={play.video_url}
          autoPlay
          controls
          className="aspect-video w-full bg-black"
        />
        <div className="flex flex-col gap-1 text-sm">
          <div className="font-medium text-foreground">{play.description}</div>
          <div className="flex items-center gap-2 font-mono text-xs text-muted-foreground">
            <span>{play.game_date}</span>
            <span>·</span>
            <span>{play.away} @ {play.home}</span>
            <span>·</span>
            <span>Q{play.period} {play.clock}</span>
            {play.shot_distance != null && (
              <>
                <span>·</span>
                <span>{play.shot_distance}ft {play.shot_zone}</span>
              </>
            )}
          </div>
        </div>
        <button
          onClick={onClose}
          className="self-end font-mono text-xs text-muted-foreground hover:text-foreground"
        >
          Close (Esc)
        </button>
      </div>
    </div>
  );
}
