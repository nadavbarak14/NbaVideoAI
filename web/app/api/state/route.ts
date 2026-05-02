import fs from "node:fs";
import path from "node:path";
import { NextRequest } from "next/server";

export const dynamic = "force-dynamic";

const STATE_PATH = path.resolve(process.cwd(), "..", "state", "current.json");

function readState(): string {
  try {
    return fs.readFileSync(STATE_PATH, "utf8");
  } catch {
    return JSON.stringify({ view: "empty" });
  }
}

export async function GET(_req: NextRequest) {
  const stream = new ReadableStream({
    start(controller) {
      const send = (data: string) => {
        controller.enqueue(new TextEncoder().encode(`data: ${data}\n\n`));
      };
      send(readState());
      let lastMtime = 0;
      try {
        lastMtime = fs.statSync(STATE_PATH).mtimeMs;
      } catch {}
      const interval = setInterval(() => {
        try {
          const m = fs.statSync(STATE_PATH).mtimeMs;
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
      // @ts-expect-error
      controller.signal?.addEventListener?.("abort", () => {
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
