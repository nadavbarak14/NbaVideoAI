"use client";
import { useEffect, useState } from "react";

function initials(name: string | null | undefined): string {
  if (!name) return "·";
  const parts = name.trim().split(/\s+/).slice(0, 2);
  return parts.map((p) => p[0]?.toUpperCase() ?? "").join("") || "·";
}

export function PlayerAvatar({
  playerId,
  teamId,
  name,
  size = 56,
}: {
  playerId?: number | null;
  teamId?: number | null;
  name?: string | null;
  size?: number;
}) {
  const [errored, setErrored] = useState(false);
  useEffect(() => {
    setErrored(false);
  }, [playerId]);

  if (!playerId) return null;
  const src = `https://cdn.nba.com/headshots/nba/latest/1040x760/${playerId}.png`;
  const teamLogo = teamId
    ? `https://cdn.nba.com/logos/nba/${teamId}/global/L/logo.svg`
    : null;

  return (
    <div
      className="relative shrink-0 overflow-hidden rounded-md border border-border"
      style={{
        width: size,
        height: size,
        background:
          "radial-gradient(ellipse at 50% 25%, oklch(0.74 0.165 50 / 0.28), transparent 70%), linear-gradient(180deg, oklch(0.235 0.008 70), oklch(0.155 0.008 70))",
        boxShadow:
          "0 0 0 1px oklch(0.74 0.165 50 / 0.18) inset, 0 6px 24px -10px oklch(0.74 0.165 50 / 0.55)",
      }}
    >
      {errored ? (
        <div
          className="flex h-full w-full items-center justify-center font-display font-extrabold uppercase tracking-tight text-foreground/85"
          style={{ fontSize: Math.round(size * 0.4) }}
        >
          {initials(name)}
        </div>
      ) : (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={src}
          alt={name ?? "player"}
          referrerPolicy="no-referrer"
          className="absolute inset-0 h-full w-full object-cover object-top"
          onError={() => setErrored(true)}
        />
      )}
      {teamLogo && (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={teamLogo}
          alt=""
          className="absolute bottom-0.5 right-0.5 h-3.5 w-3.5 opacity-90 drop-shadow-[0_1px_2px_rgba(0,0,0,0.6)]"
          onError={(e) => ((e.currentTarget as HTMLImageElement).style.display = "none")}
        />
      )}
    </div>
  );
}
