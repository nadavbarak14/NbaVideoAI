export function EmptyState() {
  return (
    <div className="flex h-full w-full flex-col items-center justify-center gap-6 p-12 text-center">
      <h1 className="text-3xl font-semibold tracking-tight">NBA Search</h1>
      <p className="max-w-md text-balance text-sm text-muted-foreground">
        Run the <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs">
          /nba-search
        </code> skill in Claude Code to populate this view.
      </p>
      <ul className="space-y-1 font-mono text-xs text-muted-foreground">
        <li>"LeBron's bad-pass turnovers vs Houston"</li>
        <li>"Tatum corner threes when Brown is on the floor"</li>
        <li>"Avdija paint finishes vs SAS this series, Wemby on/off"</li>
      </ul>
    </div>
  );
}
