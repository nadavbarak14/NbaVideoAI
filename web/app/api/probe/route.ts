import { NextRequest } from "next/server";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

const PLACEHOLDER_ETAG = '"2dd8e05a98fc6949fa7ec979b0905464:1754501139.183376"';
const PLACEHOLDER_CL = "31580089";

export async function GET(req: NextRequest) {
  const u =
    req.nextUrl.searchParams.get("u") ||
    "https://videos.nba.com/nba/pbp/media/2026/04/12/0022501192/531/f19f9868-0b39-6597-e652-5695ddcbaedc_1280x720.mp4";
  const upstream = await fetch(u, { method: "HEAD" });
  const etag = upstream.headers.get("etag") ?? "";
  const cl = upstream.headers.get("content-length") ?? "";
  const isPlaceholder = etag === PLACEHOLDER_ETAG || cl === PLACEHOLDER_CL;
  return Response.json({
    url: u,
    status: upstream.status,
    etag,
    content_length: cl,
    placeholder: isPlaceholder,
    region: process.env.VERCEL_REGION ?? "unknown",
  });
}
