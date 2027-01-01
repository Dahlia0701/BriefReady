import { useEffect, useState } from "react";

export default function Thread({ id }) {
  const [line, setLine] = useState(null);
  useEffect(() => {
    if (!id) { setLine(null); return; }
    const measure = () => {
      const mark = document.querySelector("mark[data-on=true]"), row = document.querySelector("[data-row-on=true]"), box = document.querySelector("[data-words]");
      if (!mark || !row || !box || innerWidth < 1024) return setLine(null);
      const m = [...mark.getClientRects()].at(-1), r = row.getBoundingClientRect(), b = box.getBoundingClientRect();
      const y1 = m.top + m.height / 2, y2 = r.top + 30;
      setLine(y1 < b.top || y1 > b.bottom || y2 < 0 || y2 > innerHeight ? null : { x1: m.right + 4, y1, x2: r.left - 4, y2 });
    };
    measure();
    const later = setTimeout(measure, 350);
    addEventListener("scroll", measure, true); addEventListener("resize", measure);
    return () => { clearTimeout(later); removeEventListener("scroll", measure, true); removeEventListener("resize", measure); };
  }, [id]);
  if (!line) return null;
  const { x1, y1, x2, y2 } = line, bend = Math.max(40, (x2 - x1) / 2);
  return <svg key={id} aria-hidden className="thread pointer-events-none fixed inset-0 z-20 size-full"><path pathLength="1" d={`M${x1} ${y1} C${x1 + bend} ${y1} ${x2 - bend} ${y2} ${x2} ${y2}`} fill="none" stroke="var(--color-pen)" strokeWidth="3" /><circle cx={x1} cy={y1} r="5" fill="var(--color-pen)" /><circle cx={x2} cy={y2} r="5" fill="var(--color-pen)" /></svg>;
}
