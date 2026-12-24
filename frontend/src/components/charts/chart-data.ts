export type HistoryPoint = { timestamp_utc: string; value: number | null };
export type ForecastPoint = { timestamp_utc: string; value: number };

export function timeSeriesRows(history: HistoryPoint[], forecast: ForecastPoint[]) {
  const rows = new Map<string, { timestamp_utc: string; history: number | null; forecast: number | null }>();
  for (const point of history) {
    rows.set(point.timestamp_utc, { timestamp_utc: point.timestamp_utc, history: point.value, forecast: null });
  }
  for (const point of forecast) {
    const row = rows.get(point.timestamp_utc) ?? { timestamp_utc: point.timestamp_utc, history: null, forecast: null };
    row.forecast = point.value;
    rows.set(point.timestamp_utc, row);
  }
  return [...rows.values()].sort((left, right) => left.timestamp_utc.localeCompare(right.timestamp_utc));
}
