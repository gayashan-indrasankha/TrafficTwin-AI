/** A Porto cell is one hundredth of a degree wide and high. Its name holds the number of its south-west corner. */
export function corner(cell: string): [number, number] {
  const match = /^porto-g01-(-?\d+)-(-?\d+)$/.exec(cell);
  if (!match) throw new Error("Invalid Porto cell");
  return [Number(match[1]), Number(match[2])];
}

/** The four corners as longitude and latitude, closed for GeoJSON. */
export function outline(cell: string): [number, number][] {
  const [x, y] = corner(cell);
  return [[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]].map(([a, b]) => [a / 100, b / 100]);
}

export const speedStops = [[0, "#c9302c"], [30, "#eda52f"], [60, "#178a5e"]] as const;

/** The same colours as on the map, for parts of the page that are not drawn by the map. */
export function speedColor(speed: number): string {
  const [low, high] = speed < 30 ? [speedStops[0], speedStops[1]] : [speedStops[1], speedStops[2]];
  const share = Math.min(Math.max((speed - low[0]) / 30, 0), 1);
  return `color-mix(in srgb, ${high[1]} ${Math.round(share * 100)}%, ${low[1]})`;
}
