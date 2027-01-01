/** Extract explicitly written counts only. Never infer row counts from dates. */
export function recordedCounts(description: string): string {
  return [...description.matchAll(/(?:^|[:,;]\s*)([\d,]+)\s+(?:(?:observed|simulated|synthetic)\s+)?(runs|trips|rows|points)\b/g)]
    .map((match) => `${match[1]} ${match[2]}`).join("; ") || "Not recorded";
}

/** The sole allowlisted fixture is simple unquoted CSV, not arbitrary uploaded CSV. */
export function fixturePreview(csv: string) {
  const lines = csv.trimEnd().split(/\r?\n/);
  const columns = lines[0].split(",").map((name, index) => name || `timestamp_local_${index + 1}`);
  const rows = lines.slice(1, 6).map((line) => {
    const cells = line.split(",");
    if (cells.length !== columns.length) throw new Error("Unexpected fixture columns");
    return cells.map((value) => value === "" ? null : value);
  });
  return { columns, rows };
}

export function webSource(value: string): boolean {
  try { return ["https:", "http:"].includes(new URL(value).protocol); } catch { return false; }
}
