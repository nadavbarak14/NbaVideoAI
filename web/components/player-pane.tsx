"use client";
import { useState } from "react";
import { Play } from "@/lib/state";
import {
  recordClips,
  transcodeToMp4,
  extFromMime,
  downloadBlob,
  type RecordProgress,
} from "@/lib/clip-record";
import type { ClipItem } from "@/lib/clip-record";

function playToClipItem(play: Play): ClipItem {
  return {
    key: `${play.game_id}:${play.event_id}`,
    game_id: play.game_id,
    event_id: play.event_id,
    description: play.description,
    game_date: play.game_date,
    period: play.period,
    clock: play.clock,
    home: play.home,
    away: play.away,
    video_url: play.video_url,
    thumb_url: play.thumb_url,
    shot_made: play.shot_made ?? null,
  };
}

function DownloadButton({ play }: { play: Play }) {
  const [progress, setProgress] = useState<RecordProgress | null>(null);
  const [error, setError] = useState<string | null>(null);
  const busy = progress != null && progress.value < 1;

  const onClick = async () => {
    setError(null);
    setProgress({ phase: "Starting", value: 0 });
    try {
      const { blob, mime } = await recordClips([playToClipItem(play)], setProgress);
      const ext = extFromMime(mime);
      const finalBlob = ext === "mp4" ? blob : await transcodeToMp4(blob, ext, setProgress);
      const safe = play.description.replace(/[^a-z0-9]+/gi, "-").slice(0, 40).toLowerCase();
      downloadBlob(finalBlob, `nba-${play.game_date}-${safe}.mp4`);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setTimeout(() => setProgress(null), 1500);
    }
  };

  return (
    <div className="flex flex-col items-end gap-1">
      <button
        onClick={onClick}
        disabled={busy}
        className="rounded bg-accent-warm px-3 py-1.5 font-display text-xs font-extrabold uppercase tracking-[0.14em] text-background shadow-[0_4px_18px_-6px_oklch(0.74_0.165_50/0.6)] transition-all hover:brightness-110 disabled:opacity-50"
      >
        {busy ? progress?.phase ?? "Recording" : "Download"}
      </button>
      {progress && (
        <div className="w-44">
          <div className="h-1 overflow-hidden rounded-full bg-foreground/[0.08]">
            <div
              className="h-full rounded-full bg-accent-warm transition-all"
              style={{ width: `${Math.max(2, Math.min(100, progress.value * 100))}%` }}
            />
          </div>
          <div className="mt-0.5 text-right font-mono text-[9px] tabular-nums text-muted-foreground">
            {Math.round(progress.value * 100)}%
          </div>
        </div>
      )}
      {error && (
        <div className="max-w-xs text-right font-mono text-[10px] text-negative">
          {error}
        </div>
      )}
    </div>
  );
}

export function PlayerPane({ play }: { play: Play | null }) {
  if (!play) {
    return (
      <div className="flex h-full items-center justify-center bg-background font-mono text-xs uppercase tracking-wider text-muted-foreground">
        Select a play to begin
      </div>
    );
  }
  return (
    <div className="flex h-full min-h-0 flex-col overflow-auto">
      <div className="mx-auto w-full max-w-4xl px-6 pt-6">
        <div className="overflow-hidden rounded-lg border border-border bg-black shadow-[0_0_60px_-15px_oklch(0.74_0.165_50/0.25)]">
          <div className="aspect-video w-full">
            <video
              key={play.video_url}
              src={play.video_url}
              autoPlay
              controls
              className="h-full w-full"
            />
          </div>
        </div>
      </div>
      <div className="mx-auto flex w-full max-w-4xl flex-col gap-4 px-6 py-6">
        <div className="flex items-start justify-between gap-4">
          <h2 className="font-display text-2xl font-extrabold uppercase leading-tight tracking-tight text-foreground">
            {play.description}
          </h2>
          <div className="flex flex-col items-end gap-2">
            <DownloadButton play={play} />
            <a
              href={play.video_url}
              target="_blank"
              rel="noopener noreferrer"
              className="font-mono text-[10px] uppercase tracking-[0.16em] text-muted-foreground hover:text-accent-warm"
            >
              Open clip ↗
            </a>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
          <span>{play.game_date}</span>
          <span className="text-foreground/30">·</span>
          <span className="text-foreground">
            {play.away} <span className="text-muted-foreground">@</span> {play.home}
          </span>
          <span className="text-foreground/30">·</span>
          <span>Q{play.period} {play.clock}</span>
          {play.season_type && play.season_type !== "Regular Season" && (
            <>
              <span className="text-foreground/30">·</span>
              <span className="rounded border border-accent-warm/40 bg-accent-warm/10 px-1.5 py-0.5 text-[10px] tracking-widest text-accent-warm">
                {play.season_type}
              </span>
            </>
          )}
        </div>
        <dl className="grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-3 lg:grid-cols-6">
          {play.shot_distance != null && (
            <Stat label="Distance" value={`${play.shot_distance} ft`} />
          )}
          {play.shot_zone && <Stat label="Zone" value={play.shot_zone} />}
          {play.shot_area && <Stat label="Side" value={play.shot_area} />}
          {play.shot_made != null && (
            <Stat
              label="Result"
              value={play.shot_made ? "Made" : "Missed"}
              tone={play.shot_made ? "positive" : "negative"}
            />
          )}
          {play.assisted != null && (
            <Stat label="Setup" value={play.assisted ? "Assist" : "Self" } />
          )}
          {play.score_diff != null && (
            <Stat
              label="Margin"
              value={
                play.score_diff > 0
                  ? `+${play.score_diff}`
                  : `${play.score_diff}`
              }
              tone={
                play.score_diff > 0 ? "positive" : play.score_diff < 0 ? "negative" : "neutral"
              }
            />
          )}
          {play.blocked != null && play.blocked && (
            <Stat label="Blocked" value="Yes" tone="negative" />
          )}
        </dl>
      </div>
    </div>
  );
}

function Stat({
  label,
  value,
  tone = "neutral",
}: {
  label: string;
  value: string;
  tone?: "neutral" | "positive" | "negative";
}) {
  const valueColor =
    tone === "positive"
      ? "text-positive"
      : tone === "negative"
      ? "text-negative"
      : "text-foreground";
  return (
    <div className="flex flex-col gap-1 border-l border-border pl-3">
      <dt className="font-mono text-[9px] uppercase tracking-[0.18em] text-muted-foreground">
        {label}
      </dt>
      <dd className={"font-display text-lg font-extrabold uppercase leading-none tracking-tight " + valueColor}>
        {value}
      </dd>
    </div>
  );
}
