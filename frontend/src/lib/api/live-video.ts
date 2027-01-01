import { responseError, type VideoAccuracy, type VideoVersionId } from "@/lib/api/client";
import type { VideoAnalysis } from "@/lib/contracts/VideoAnalysis";

export type LiveCrossing = { track_id: number; class: string; zone_id: string; direction: string; time_s: number };
export type LiveFrame = {
  type: "frame";
  time_s: number;
  /** Clip seconds per real second, so 1 is real time. */
  speed: number;
  /** Corners in the 1280 x 720 picture. */
  boxes: { box_px: [number, number, number, number]; track_id: number; class: string }[];
  lines: { id: string; points_px: [number, number][] }[];
  /** Vehicles that were counted in this frame. */
  crossings: LiveCrossing[];
  /** Only sent when a count changed. Holds only the parts of the clip that were played. */
  counts?: VideoAnalysis["counts"];
};
export type LiveMessage =
  | { type: "status"; message: string }
  | LiveFrame
  | { type: "done"; accuracy: VideoAccuracy }
  | { type: "error"; message: string };

/** Splits the stream into messages: two lengths (4 bytes each, big-endian), then the JSON and the JPEG picture. */
export async function* readMessages(body: ReadableStream<Uint8Array<ArrayBuffer>>): AsyncGenerator<[LiveMessage, Uint8Array<ArrayBuffer>]> {
  const reader = body.getReader();
  let waiting = new Uint8Array(0);
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) {
        if (waiting.length) throw new Error("The detection stream stopped too early.");
        return;
      }
      const joined = new Uint8Array(waiting.length + value.length);
      joined.set(waiting);
      joined.set(value, waiting.length);
      waiting = joined;
      while (waiting.length >= 8) {
        const sizes = new DataView(waiting.buffer, waiting.byteOffset);
        const textEnd = 8 + sizes.getUint32(0);
        const end = textEnd + sizes.getUint32(4);
        if (waiting.length < end) break;
        const message = JSON.parse(new TextDecoder().decode(waiting.subarray(8, textEnd))) as LiveMessage;
        const picture = waiting.slice(textEnd, end);
        waiting = waiting.subarray(end);
        yield [message, picture];
      }
    }
  } finally {
    await reader.cancel().catch(() => {});
  }
}

/** Starts the recording on the server, which detects the vehicles in each frame right before it sends it. */
export async function playWithDetection(clipId: string, version: VideoVersionId, signal: AbortSignal) {
  const response = await fetch("/api/v1/video/live", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ clip_id: clipId, version }),
    cache: "no-store", signal,
  });
  if (!response.ok || !response.body) throw await responseError(response);
  return readMessages(response.body);
}
