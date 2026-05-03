"use client";
import { Patterns, Play } from "@/lib/state";
import { ActiveFilters } from "@/lib/patterns";
import { generateInsights } from "@/lib/insights";
import { PatternsPanel } from "./patterns-panel";
import { TrendPanel } from "./trend-panel";
import { ScopeSelector } from "./scope-selector";
import { useState, ReactNode } from "react";

export function InsightsPane({
  patterns,
  filters,
  onToggleFilter,
  analystNotes,
  expanded,
  onToggleExpanded,
  scope,
  onScopeChange,
  totalGames,
  scopedPlays,
}: {
  patterns: Patterns | null;
  filters: ActiveFilters;
  onToggleFilter: (key: string, value: string) => void;
  analystNotes?: string | null;
  expanded?: boolean;
  onToggleExpanded?: () => void;
  scope: number | "all";
  onScopeChange: (v: number | "all") => void;
  totalGames: number;
  scopedPlays: Play[];
}) {
  if (!patterns) {
    return (
      <div className="flex h-full flex-col bg-surface/30">
        <Header
          expanded={!!expanded}
          onToggleExpanded={onToggleExpanded}
          scope={scope}
          onScopeChange={onScopeChange}
          totalGames={totalGames}
        />
        <div className="flex flex-1 items-center justify-center px-4 text-center font-mono text-xs text-muted-foreground">
          Not enough data for analysis at this scope.
        </div>
      </div>
    );
  }
  const insights = generateInsights(patterns);
  return (
    <div className="flex h-full min-h-0 flex-col overflow-auto bg-surface/30">
      <Header
        expanded={!!expanded}
        onToggleExpanded={onToggleExpanded}
        scope={scope}
        onScopeChange={onScopeChange}
        totalGames={totalGames}
      />

      <CollapsibleSection title="Insights" defaultOpen wide={expanded}>
        <ul className="flex flex-col gap-2.5 font-sans text-[13px] leading-snug text-foreground">
          {insights.map((line, i) => (
            <li key={i} className="flex gap-3">
              <span className="mt-[7px] inline-block h-1 w-1 shrink-0 rounded-full bg-accent-warm" />
              <span>{line}</span>
            </li>
          ))}
        </ul>
      </CollapsibleSection>

      <CollapsibleSection
        title="Trend"
        subtitle="game-by-game FG%"
        defaultOpen
        wide={expanded}
      >
        <TrendPanel plays={scopedPlays} />
      </CollapsibleSection>

      {analystNotes && analystNotes.trim() && (
        <CollapsibleSection
          title="Analyst Notes"
          subtitle="free-form read"
          defaultOpen={!!expanded}
          tinted
          wide={expanded}
        >
          <article className="font-serif text-[14.5px] leading-[1.62] text-foreground/95 [&_strong]:font-semibold [&_strong]:text-foreground">
            <AnalystProse text={analystNotes} />
          </article>
        </CollapsibleSection>
      )}

      <CollapsibleSection
        title="Patterns"
        subtitle="click to filter"
        defaultOpen
        wide={expanded}
      >
        <PatternsPanel
          patterns={patterns}
          filters={filters}
          onToggle={onToggleFilter}
          wide={!!expanded}
        />
      </CollapsibleSection>
    </div>
  );
}

function Header({
  expanded,
  onToggleExpanded,
  scope,
  onScopeChange,
  totalGames,
}: {
  expanded: boolean;
  onToggleExpanded?: () => void;
  scope: number | "all";
  onScopeChange: (v: number | "all") => void;
  totalGames: number;
}) {
  return (
    <div className="relative flex items-center justify-between gap-2 border-b border-border bg-surface/60 pr-3">
      <ScopeSelector value={scope} onChange={onScopeChange} totalGames={totalGames} />
      {onToggleExpanded && (
        <button
          onClick={onToggleExpanded}
          className="rounded border border-border bg-surface px-2.5 py-1 font-mono text-[10px] uppercase tracking-wider text-foreground transition-colors hover:border-accent-warm/50 hover:text-accent-warm"
          title={expanded ? "Restore video view" : "Expand over video"}
        >
          {expanded ? "⇤ collapse" : "expand ⇥"}
        </button>
      )}
      <div className="court-rule absolute inset-x-0 bottom-0 opacity-50" />
    </div>
  );
}

function CollapsibleSection({
  title,
  subtitle,
  defaultOpen = true,
  tinted = false,
  wide = false,
  children,
}: {
  title: string;
  subtitle?: string;
  defaultOpen?: boolean;
  tinted?: boolean;
  wide?: boolean;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <section className={"border-b border-border " + (tinted ? "bg-foreground/[0.025]" : "")}>
      <button
        onClick={() => setOpen((v) => !v)}
        className="group flex w-full items-baseline gap-3 px-4 py-3 text-left transition-colors hover:bg-foreground/[0.04]"
        aria-expanded={open}
      >
        <span className="font-mono text-[10px] tabular-nums text-muted-foreground transition-transform group-hover:text-accent-warm">
          {open ? "▾" : "▸"}
        </span>
        <span className="font-display text-base font-extrabold uppercase tracking-[0.06em] leading-none text-foreground">
          {title}
        </span>
        {subtitle && (
          <span className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
            {subtitle}
          </span>
        )}
      </button>
      {open && (
        <div className="px-4 pb-4">
          <div className={wide ? "mx-auto w-full max-w-5xl" : ""}>{children}</div>
        </div>
      )}
    </section>
  );
}

function AnalystProse({ text }: { text: string }) {
  // Split by double newlines, render paragraphs. Bold ALL-CAPS phrases.
  const paragraphs = text.split(/\n\n+/);
  return (
    <>
      {paragraphs.map((p, i) => {
        const html = p.replace(
          /\b([A-Z][A-Z' \-]{2,}[A-Z])\b\.?/g,
          (m) => `<strong>${m}</strong>`
        );
        return (
          <p
            key={i}
            className="mb-3 last:mb-0"
            dangerouslySetInnerHTML={{ __html: html }}
          />
        );
      })}
    </>
  );
}
