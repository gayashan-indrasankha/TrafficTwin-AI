import { expect, it } from "vitest";

import { readMessages } from "./live-video";

function pack(message: object, picture: number[] = []) {
  const text = new TextEncoder().encode(JSON.stringify(message));
  const data = new Uint8Array(8 + text.length + picture.length);
  new DataView(data.buffer).setUint32(0, text.length);
  new DataView(data.buffer).setUint32(4, picture.length);
  data.set(text, 8);
  data.set(picture, 8 + text.length);
  return data;
}

const stream = (data: Uint8Array<ArrayBuffer>, step: number) => new ReadableStream<Uint8Array<ArrayBuffer>>({
  start(controller) {
    for (let i = 0; i < data.length; i += step) controller.enqueue(data.slice(i, i + step));
    controller.close();
  },
});

const both = new Uint8Array([...pack({ type: "status", message: "é" }), ...pack({ type: "frame" }, [1, 2, 3])]);

it.each([1, 7, 1000])("puts messages together from pieces of %i bytes", async (step) => {
  const found = [];
  for await (const [message, picture] of readMessages(stream(both, step))) found.push([message, [...picture]]);
  expect(found).toEqual([[{ type: "status", message: "é" }, []], [{ type: "frame" }, [1, 2, 3]]]);
});

it("reports a stream that ends in the middle of a message", async () => {
  await expect(async () => {
    for await (const item of readMessages(stream(both.slice(0, -1), 50))) void item;
  }).rejects.toThrow("stopped too early");
});
