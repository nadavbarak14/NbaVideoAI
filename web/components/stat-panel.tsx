import { AutoStats } from "@/lib/state";

export function StatPanel({ answer, label }: { answer: AutoStats; label?: string }) {
  return (
    <aside className="flex flex-col gap-6 border-r border-border p-6">
      {label && (
        <div className="text-[11px] uppercase tracking-wider text-muted-foreground">
          {label}
        </div>
      )}
      <div className="flex items-baseline gap-3">
        <div className="font-mono text-5xl tabular-nums">
          {answer.pct ?? answer.count}
        </div>
        {answer.pct && (
          <div className="font-mono text-sm text-muted-foreground tabular-nums">
            {answer.made}/{answer.attempts}
          </div>
        )}
      </div>
      <div className="text-sm text-muted-foreground">{answer.headline}</div>
    </aside>
  );
}
