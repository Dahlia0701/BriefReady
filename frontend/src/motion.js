export const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

export function cut(from, to, spans) {
  const points = new Set([from, to]);
  for (const s of spans) for (const p of [s.start, s.end]) if (p > from && p < to) points.add(p);
  const sorted = [...points].sort((x, y) => x - y);
  return sorted.slice(0, -1).map((start, n) => ({ start, end: sorted[n + 1], spans: spans.filter((s) => s.start <= start && s.end >= sorted[n + 1]) }));
}
