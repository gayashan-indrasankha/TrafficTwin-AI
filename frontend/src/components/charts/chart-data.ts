export type HistoryPoint = { timestamp_utc: string; value: number | null };
export type ForecastPoint = { timestamp_utc: string; value: number };

export function timeSeriesRows(history: HistoryPoint[], forecast: ForecastPoint[]) {
  const rows = new Map<string, { timestamp_utc: string; minute_utc: number; history: number | null; forecast: number | null }>();
  const makeRow = (timestamp_utc: string) => ({
    timestamp_utc,
    minute_utc: Date.parse(timestamp_utc) / 60_000,
    history: null as number | null,
    forecast: null as number | null,
  });
  for (const point of history) {
    rows.set(point.timestamp_utc, { ...makeRow(point.timestamp_utc), history: point.value });
  }
  for (const point of forecast) {
    const row = rows.get(point.timestamp_utc) ?? makeRow(point.timestamp_utc);
    row.forecast = point.value;
    rows.set(point.timestamp_utc, row);
  }
  return [...rows.values()].sort((left, right) => left.minute_utc - right.minute_utc);
}
