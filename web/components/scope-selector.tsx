"use client";

const OPTIONS: { value: number | "all"; label: string }[] = [
  { value: "all", label: "All" },
  { value: 20, label: "L20" },
  { value: 10, label: "L10" },
  { value: 5, label: "L5" },
];

export function ScopeSelector({
  value,
  onChange,
  totalGames,
}: {
  value: number | "all";
  onChange: (v: number | "all") => void;
  totalGames: number;
}) {
  return (
    <div className="flex items-center gap-1 px-3 py-2.5">
      <span className="mr-2 font-mono text-[9px] uppercase tracking-[0.18em] text-muted-foreground">
        scope
      </span>
      {OPTIONS.map((o) => {
        const disabled = typeof o.value === "number" && o.value > totalGames;
        const active = value === o.value;
        return (
          <button
            key={String(o.value)}
            disabled={disabled}
            onClick={() => onChange(o.value)}
            className={
              "rounded-sm px-2 py-1 font-mono text-[10px] uppercase tracking-wider transition-all " +
              (active
                ? "bg-accent-warm text-background shadow-[0_0_0_1px_var(--accent-warm)]"
                : disabled
                ? "text-muted-foreground/40"
                : "text-muted-foreground hover:bg-foreground/10 hover:text-foreground")
            }
          >
            {o.label}
          </button>
        );
      })}
    </div>
  );
}
