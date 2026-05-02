import { Badge } from "@/components/ui/badge";

const HIDE = new Set(["limit", "order", "season", "season_type", "split_by"]);

export function FilterChips({ filters }: { filters: Record<string, unknown> }) {
  const entries = Object.entries(filters).filter(
    ([k, v]) => !HIDE.has(k) && v !== null && v !== undefined && v !== ""
  );
  if (!entries.length) return null;
  return (
    <div className="flex flex-wrap gap-1.5">
      {entries.map(([k, v]) => (
        <Badge key={k} variant="outline" className="font-mono text-[10px]">
          {k}: {Array.isArray(v) ? v.join(", ") : String(v)}
        </Badge>
      ))}
    </div>
  );
}
