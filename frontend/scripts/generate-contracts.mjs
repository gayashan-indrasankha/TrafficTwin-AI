import { mkdir, readdir, writeFile } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { compileFromFile } from "json-schema-to-typescript";

const frontendRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const schemaRoot = resolve(frontendRoot, "..", "contracts");
const outputRoot = join(frontendRoot, "src", "lib", "contracts");

await mkdir(outputRoot, { recursive: true });
for (const filename of (await readdir(schemaRoot)).filter((name) => name.endsWith(".schema.json")).sort()) {
  const name = filename.slice(0, -".schema.json".length);
  const content = await compileFromFile(join(schemaRoot, filename), {
    bannerComment: "/* Generated from contracts/. Do not edit by hand. */",
  });
  await writeFile(join(outputRoot, `${name}.ts`), content, "utf8");
}
