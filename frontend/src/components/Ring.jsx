import { useEffect, useRef, useState } from "react";
import { calm } from "../motion.js";
import { count } from "../text.js";

function useCount(target) {
  const [n, setN] = useState(target);
  const from = useRef(calm() ? target : 0);
  useEffect(() => {
    const start = performance.now(), a = from.current;
    let frame;
    const tick = (t) => { const p = calm() ? 1 : Math.min(1, (t - start) / 600); const v = Math.round(a + (target - a) * (1 - (1 - p) ** 3)); from.current = v; setN(v); if (p < 1) frame = requestAnimationFrame(tick); };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [target]);
  return n;
}

export default function Ring({ analysis }) {
  const total = analysis.items.length || 1;
  const settled = useCount(count(analysis, "confirmed"));
  let start = 0;
  return (
    <svg viewBox="0 0 100 100" className="size-24 shrink-0 sm:size-28" role="img" aria-label={`${count(analysis, "confirmed")} of ${analysis.items.length} points settled`}>
      <circle cx="50" cy="50" r="42" fill="none" stroke="var(--color-line)" strokeWidth="11" />
      {[["confirmed", "--color-m-yes"], ["unclear", "--color-m-ask"], ["missing", "--color-m-gap"]].map(([s, color]) => {
        const size = (count(analysis, s) / total) * 100, at = start; start += size;
        return <circle key={s} cx="50" cy="50" r="42" fill="none" pathLength="100" stroke={`var(${color})`} strokeWidth="11" strokeDasharray={`${Math.max(0, size - 1.2)} 100`} strokeDashoffset={-at} transform="rotate(-90 50 50)" style={{ transition: "stroke-dasharray .6s, stroke-dashoffset .6s" }} />;
      })}
      <text x="50" y="52" textAnchor="middle" className="fill-ink font-head text-[28px] font-bold">{settled}</text>
      <text x="50" y="67" textAnchor="middle" className="fill-ink text-[12px]">of {analysis.items.length}</text>
    </svg>
  );
}
