// Bakes state/current.json (lives outside the Next.js project) into a path
// that gets bundled with the Vercel serverless function. Runs at prebuild.
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const webRoot = resolve(here, "..");
const repoRoot = resolve(webRoot, "..");
// Prefer the deploy snapshot (committed to git) so Vercel always has something
// to bake. Fall back to the live current.json for local builds.
const CANDIDATES = [
  resolve(repoRoot, "state", "demo.json"),
  resolve(repoRoot, "state", "current.json"),
];
const DST = resolve(webRoot, "app", "api", "state", "state-bundle.json");

mkdirSync(dirname(DST), { recursive: true });

let payload = null;
let usedSrc = null;
for (const src of CANDIDATES) {
  if (!existsSync(src)) continue;
  try {
    const raw = readFileSync(src, "utf8");
    JSON.parse(raw); // sanity check
    payload = raw;
    usedSrc = src;
    break;
  } catch (e) {
    console.warn(`[bake-state] ${src} exists but is not valid JSON: ${e.message}`);
  }
}
if (payload) {
  console.log(`[bake-state] copied ${usedSrc} -> ${DST}`);
} else {
  console.warn(`[bake-state] no state found in ${CANDIDATES.join(", ")}; using empty`);
  payload = JSON.stringify({ view: "empty" });
}
writeFileSync(DST, payload);
