import fs from "node:fs";
import path from "node:path";
import { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

// Dev: live file at repo root, watched for mtime changes.
const DEV_STATE_PATH = path.resolve(process.cwd(), "..", "state", "current.json");
// Prod (Vercel): baked into the function bundle by scripts/bake-state.mjs at prebuild.
const BAKED_STATE_PATH = path.resolve(process.cwd(), "app", "api", "state", "state-bundle.json");

function readState(): string {
  for (const p of [DEV_STATE_PATH, BAKED_STATE_PATH]) {
    try {
      const raw = fs.readFileSync(p, "utf8");
      return JSON.stringify(JSON.parse(raw));
    } catch {
      /* try next */
    }
  }
  return JSON.stringify({ view: "empty" });
}

function devFileExists(): boolean {
  try {
    fs.statSync(DEV_STATE_PATH);
    return true;
  } catch {
    return false;
  }
}

export async function GET(_req: NextRequest) {
  const stream = new ReadableStream({
    start(controller) {
      const send = (data: string) => {
        controller.enqueue(new TextEncoder().encode(`data: ${data}\n\n`));
      };
      send(readState());

      // Only watch when the dev file exists — on Vercel we just send the
      // baked-in state once and keep the connection open as a no-op.
      if (!devFileExists()) {
        const idle = setTimeout(() => controller.close(), 60 * 1000);
        _req.signal?.addEventListener?.("abort", () => clearTimeout(idle));
        return;
      }

      let lastMtime = 0;
      try {
        lastMtime = fs.statSync(DEV_STATE_PATH).mtimeMs;
      } catch {}
      const interval = setInterval(() => {
        try {
          const m = fs.statSync(DEV_STATE_PATH).mtimeMs;
          if (m !== lastMtime) {
            lastMtime = m;
            send(readState());
          }
        } catch {
          /* file missing — keep ticking */
        }
      }, 400);
      const timer = setTimeout(() => {
        clearInterval(interval);
        controller.close();
      }, 30 * 60 * 1000);
      _req.signal?.addEventListener?.("abort", () => {
        clearInterval(interval);
        clearTimeout(timer);
      });
    },
  });
  return new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache, no-transform",
      Connection: "keep-alive",
    },
  });
}
