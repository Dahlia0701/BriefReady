import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { calm, cut } from "../motion.js";

const TRAYS = [["confirmed", "Confirmed"], ["unclear", "Unclear"], ["missing", "Missing"]];

function Chip({ point, from }) {
  const ref = useRef();
  useLayoutEffect(() => {
    const start = from?.getBoundingClientRect();
    if (!start || calm()) return;
    const end = ref.current.getBoundingClientRect();
    ref.current.animate([{ transform: `translate(${start.left - end.left}px, ${start.top - end.top}px) scale(1.15)`, opacity: 0.9 }, { transform: "none", opacity: 1 }], { duration: 480, easing: "cubic-bezier(.4, 0, .15, 1)" });
  }, []);
  return <span ref={ref} className={`m-${point.status} rounded-md bg-(--m) px-2 py-0.5 text-sm font-bold break-words text-dark ${from ? "relative z-10" : "pop"}`}>{point.excluded ? `No ${point.label.toLowerCase()}` : point.label}</span>;
}

export default function Sorter({ text, points = [], pace = 700, paused = false, onDone, textClass = "text-xl", trayClass = "min-h-24" }) {
  const [shown, setShown] = useState(0);
  const marks = useRef({});
  const done = useRef(onDone);
  done.current = onDone;

  useEffect(() => { setShown(0); marks.current = {}; }, [text]);
  useEffect(() => {
    if (paused) return;
    if (calm() && shown < points.length) { setShown(points.length); return; }
    const last = shown >= points.length;
    const timer = setTimeout(() => (last ? done.current?.() : setShown(shown + 1)), last ? 900 + pace * 2 : pace);
    return () => clearTimeout(timer);
  }, [shown, paused, points, pace]);

  const live = points.slice(0, shown);
  const spans = live.filter((p) => p.end > p.start);
  return (
    <div>
      <p className={`m-0 whitespace-pre-wrap break-words leading-relaxed ${textClass}`}>
        {cut(0, text.length, spans).map((part) => {
          const words = text.slice(part.start, part.end);
          const p = part.spans.at(-1);
          return p ? <mark key={`${part.start}-${p.id}`} ref={(el) => { if (el) part.spans.forEach((s) => { marks.current[s.id] ??= el; }); }} className={`stroke stroke-draw m-${p.status}`}>{words}</mark> : <span key={part.start}>{words}</span>;
        })}
      </p>
      <div className="mt-4 grid grid-cols-3 gap-2 sm:gap-3">
        {TRAYS.map(([status, name]) => {
          const mine = live.filter((p) => p.status === status);
          return (
            <div key={status} className={`rounded-xl border-2 border-dashed border-line p-2 sm:p-3 ${trayClass}`}>
              <p className={`mb-2 flex items-baseline justify-between gap-1 text-sm font-bold ${{ confirmed: "text-yes", unclear: "text-ask", missing: "text-gap" }[status]}`}>{name}<span key={mine.length} className="pop font-head text-xl">{mine.length}</span></p>
              <div className="flex flex-wrap gap-1.5">{mine.map((p) => <Chip key={p.id} point={p} from={marks.current[p.id]} />)}</div>
            </div>);
        })}
      </div>
    </div>
  );
}

