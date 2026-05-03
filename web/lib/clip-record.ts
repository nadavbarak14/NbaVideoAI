"use client";

export type ClipItem = {
  key: string;
  game_id: string;
  event_id: number;
  description: string;
  game_date: string;
  period: number | null;
  clock: string;
  home: string;
  away: string;
  video_url: string;
  thumb_url: string;
  shot_made?: boolean | null;
};

export type RecordProgress = {
  phase: string;
  index?: number;
  total?: number;
  /** 0..1 */
  value: number;
};

const PREFERRED_MIME_TYPES = [
  "video/mp4;codecs=avc1.42E01E,mp4a.40.2",
  "video/mp4",
  "video/webm;codecs=vp9,opus",
  "video/webm;codecs=vp8,opus",
  "video/webm",
];

function pickMimeType(): string {
  for (const t of PREFERRED_MIME_TYPES) {
    if (typeof MediaRecorder !== "undefined" && MediaRecorder.isTypeSupported(t)) {
      return t;
    }
  }
  throw new Error("MediaRecorder has no supported mime type in this browser");
}

function ensureSupport(): void {
  if (typeof window === "undefined") throw new Error("client-only");
  if (!window.isSecureContext) {
    throw new Error(
      "Screen capture requires HTTPS or localhost. Open the site via https:// or via an SSH port-forward to localhost."
    );
  }
  if (!navigator.mediaDevices?.getDisplayMedia) {
    throw new Error("This browser does not expose getDisplayMedia");
  }
  if (typeof MediaRecorder === "undefined") {
    throw new Error("This browser has no MediaRecorder");
  }
}

export async function recordClips(
  items: readonly ClipItem[],
  onProgress: (p: RecordProgress) => void
): Promise<{ blob: Blob; mime: string }> {
  if (!items.length) throw new Error("no clips selected");
  ensureSupport();

  onProgress({ phase: "Click “Allow” and pick “This tab”", value: 0.02 });

  let stream: MediaStream;
  try {
    stream = await navigator.mediaDevices.getDisplayMedia({
      video: { frameRate: { ideal: 30 } } as MediaTrackConstraints,
      audio: true,
      // Chromium-only hints to keep the picker focused on the current tab and
      // avoid the user accidentally sharing the wrong window.
      ...({
        preferCurrentTab: true,
        selfBrowserSurface: "include",
        surfaceSwitching: "exclude",
        monitorTypeSurfaces: "exclude",
      } as Record<string, unknown>),
    });
  } catch {
    throw new Error("Screen share was canceled");
  }

  let mimeType: string;
  try {
    mimeType = pickMimeType();
  } catch (e) {
    stream.getTracks().forEach((t) => t.stop());
    throw e;
  }

  const recorder = new MediaRecorder(stream, {
    mimeType,
    videoBitsPerSecond: 6_000_000,
    audioBitsPerSecond: 192_000,
  });
  const chunks: Blob[] = [];
  recorder.ondataavailable = (e) => {
    if (e.data && e.data.size > 0) chunks.push(e.data);
  };

  const overlay = document.createElement("div");
  overlay.style.cssText = [
    "position:fixed",
    "inset:0",
    "z-index:2147483647",
    "background:#000",
    "display:flex",
    "align-items:center",
    "justify-content:center",
  ].join(";");
  const video = document.createElement("video");
  video.style.cssText = "width:100%;height:100%;object-fit:contain;background:#000";
  video.autoplay = true;
  video.controls = false;
  video.playsInline = true;
  video.setAttribute("referrerpolicy", "no-referrer");

  const cap = document.createElement("div");
  cap.style.cssText = [
    "position:absolute",
    "bottom:32px",
    "left:50%",
    "transform:translateX(-50%)",
    "background:rgba(0,0,0,0.7)",
    "color:#fff",
    "padding:8px 14px",
    "border-radius:4px",
    "font:700 11px/1.3 ui-monospace,Menlo,monospace",
    "letter-spacing:0.12em",
    "text-transform:uppercase",
    "max-width:90vw",
    "white-space:nowrap",
    "overflow:hidden",
    "text-overflow:ellipsis",
  ].join(";");

  overlay.appendChild(video);
  overlay.appendChild(cap);
  document.body.appendChild(overlay);

  let userStopped = false;
  for (const t of stream.getVideoTracks()) {
    t.addEventListener("ended", () => {
      userStopped = true;
    });
  }

  const cleanup = () => {
    overlay.remove();
    stream.getTracks().forEach((t) => t.stop());
  };

  try {
    recorder.start(1000);
    await new Promise((r) => setTimeout(r, 350));

    for (let i = 0; i < items.length; i++) {
      if (userStopped) throw new Error("Screen share was stopped");
      onProgress({
        phase: `Recording ${i + 1}/${items.length}`,
        index: i,
        total: items.length,
        value: 0.05 + 0.85 * (i / items.length),
      });
      const it = items[i];
      cap.textContent = `${(i + 1).toString().padStart(2, "0")}/${items.length}  ·  ${it.description}`;
      await playOnce(video, it.video_url);
    }

    await new Promise((r) => setTimeout(r, 350));

    onProgress({ phase: "Finalizing recording", value: 0.94 });
    const stopped = new Promise<void>((resolve) => {
      recorder.onstop = () => resolve();
    });
    recorder.stop();
    await stopped;

    const blob = new Blob(chunks, { type: mimeType });
    return { blob, mime: mimeType };
  } finally {
    cleanup();
  }
}

function playOnce(video: HTMLVideoElement, src: string): Promise<void> {
  return new Promise((resolve, reject) => {
    let settled = false;
    const finish = (err?: Error) => {
      if (settled) return;
      settled = true;
      video.removeEventListener("ended", onEnd);
      video.removeEventListener("error", onErr);
      if (err) reject(err);
      else resolve();
    };
    const onEnd = () => finish();
    const onErr = () => finish(new Error(`failed to play ${src}`));
    video.addEventListener("ended", onEnd);
    video.addEventListener("error", onErr);
    video.src = src;
    video.currentTime = 0;
    video.play().catch(() => {
      /* autoplay can fail silently; the ended/error listeners will resolve */
    });
  });
}

export async function transcodeToMp4(
  input: Blob,
  inputExt: "webm" | "mp4",
  onProgress: (p: RecordProgress) => void
): Promise<Blob> {
  if (inputExt === "mp4") return input;

  onProgress({ phase: "Loading FFmpeg", value: 0.06 });
  const [{ FFmpeg }, { toBlobURL }] = await Promise.all([
    import("@ffmpeg/ffmpeg"),
    import("@ffmpeg/util"),
  ]);
  const ff = new FFmpeg();
  const base = "https://unpkg.com/@ffmpeg/core@0.12.10/dist/umd";
  await ff.load({
    coreURL: await toBlobURL(`${base}/ffmpeg-core.js`, "text/javascript"),
    wasmURL: await toBlobURL(`${base}/ffmpeg-core.wasm`, "application/wasm"),
  });

  onProgress({ phase: "Transcoding to MP4", value: 0.3 });
  const data = new Uint8Array(await input.arrayBuffer());
  await ff.writeFile("in.webm", data);

  const exit = await ff.exec([
    "-y",
    "-i", "in.webm",
    "-c:v", "libx264",
    "-preset", "ultrafast",
    "-crf", "23",
    "-c:a", "aac",
    "-b:a", "192k",
    "-movflags", "+faststart",
    "out.mp4",
  ]);
  if (exit !== 0) throw new Error(`ffmpeg transcode failed (exit ${exit})`);

  onProgress({ phase: "Finalizing", value: 0.96 });
  const out = await ff.readFile("out.mp4");
  if (typeof out === "string") throw new Error("ffmpeg returned a string");
  const mp4 = new Blob([new Uint8Array(out)], { type: "video/mp4" });

  await ff.deleteFile("in.webm").catch(() => {});
  await ff.deleteFile("out.mp4").catch(() => {});
  return mp4;
}

export function extFromMime(mime: string): "mp4" | "webm" {
  return mime.includes("mp4") ? "mp4" : "webm";
}

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30_000);
}
