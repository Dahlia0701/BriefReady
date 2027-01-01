import { Check, Pause, Play, RotateCcw, SkipBack, SkipForward, X } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "../api.js";
import { calm } from "../motion.js";

const same = (a = "", b = "") => a.toLowerCase().replace(/[’‘]/g, "'").replace(/\s/g, " ") === b.toLowerCase().replace(/[’‘]/g, "'").replace(/\s/g, " ");
const END = { confirmed: ["Confirmed", "confirmed"], unclear: ["Unclear", "unclear"], missing: ["Missing", "missing"], rejected: ["Thrown away", "missing"] };
const MAX_SLIDES = 60;

function Letters({ window: seen, quote }) {
  const size = Math.max(quote.length, 1);
  return (
    <div className="scroll grid gap-1 overflow-x-auto pb-1 font-mono text-base" aria-hidden>
      {[["Message", seen], ["Quote", quote]].map(([name, words]) => (
        <div key={name} className="flex items-center"><span className="w-20 shrink-0 font-sans text-sm text-soft">{name}</span>
          {Array.from({ length: Math.min(size, 60) }, (_, i) => <span key={i} className={`grid h-7 w-[1.35ch] min-w-[1.35ch] place-items-center transition-colors duration-100 ${same(seen[i], quote[i]) ? "bg-m-yes text-dark" : name === "Message" ? "bg-ink/15" : ""}`}>{words[i]?.trim() || "\u00a0"}</span>)}
        </div>))}
    </div>
  );
}

export function Player({ trace, quote }) {
  const slides = useMemo(() => trace.steps[0].windows.slice(-MAX_SLIDES), [trace]);
  const total = slides.length + trace.steps.length;
  const [at, setAt] = useState(0);
  const [playing, setPlaying] = useState(true);
  const focus = useRef();
  const box = useRef();
  const sliding = at < slides.length;
  const stepsShown = sliding ? 0 : at - slides.length + 1;
  const finished = at >= total - 1;

  useEffect(() => { setAt(calm() ? total - 1 : 0); setPlaying(true); }, [trace, total]);
  useEffect(() => {
    if (!playing || finished) return;
    const timer = setTimeout(() => setAt((n) => Math.min(n + 1, total - 1)), sliding ? Math.max(70, Math.min(260, 2600 / slides.length)) : 1100);
    return () => clearTimeout(timer);
  }, [playing, finished, at, sliding, total, slides.length]);
  useEffect(() => {
    const b = box.current, f = focus.current;
    if (f && b.scrollHeight > b.clientHeight) b.scrollTop = f.offsetTop - b.clientHeight / 2;
  }, [at]);

  const step = trace.steps[stepsShown - 1];
  const spans = sliding ? [slides[at]] : step?.spans ?? [];
  const color = sliding ? "" : step?.ok ? "m-confirmed" : "m-unclear";
  const edges = [...new Set([0, trace.text.length, ...spans.flat()])].sort((a, b) => a - b);
  const [word, tone] = END[trace.status];

  return (
    <div className="space-y-5">
      <div className="panel overflow-hidden">
        <div ref={box} className="relative max-h-64 overflow-y-auto p-4 text-lg leading-loose whitespace-pre-wrap break-words sm:p-5" tabIndex={0} aria-label="Message being checked">
          {edges.slice(0, -1).map((start, n) => {
            const depth = spans.filter(([a, b]) => a <= start && b >= edges[n + 1]).length;
            const words = trace.text.slice(start, edges[n + 1]);
            if (!depth) return <span key={start}>{words}</span>;
            return <span key={start} ref={focus} className={sliding ? "rounded-sm bg-pen/25 shadow-[inset_0_-3px_0_var(--color-pen)]" : `stroke ${color} ${depth > 1 ? "font-bold underline decoration-3 underline-offset-4" : ""}`}>{words}</span>;
          })}
        </div>
        <div className="space-y-4 border-t border-line p-4 sm:p-5">
          {quote && slides.length > 0 && <Letters quote={quote} window={sliding ? trace.text.slice(...slides[at]) : trace.steps[0].spans[0] ? trace.text.slice(...trace.steps[0].spans[0]) : trace.text.slice(...slides.at(-1))} />}
          <div className="flex items-center gap-2">
            <button className="btn size-11 shrink-0 p-0!" onClick={() => { if (finished) { setAt(0); setPlaying(true); } else setPlaying(!playing); }} aria-label={finished ? "Play again" : playing ? "Pause" : "Play"}>{finished ? <RotateCcw size={18} /> : playing ? <Pause size={18} /> : <Play size={18} />}</button>
            <button className="btn hidden size-11 shrink-0 p-0! sm:inline-flex" disabled={at === 0} onClick={() => { setPlaying(false); setAt(at - 1); }} aria-label="Step back"><SkipBack size={18} /></button>
            <button className="btn size-11 shrink-0 p-0!" disabled={finished} onClick={() => { setPlaying(false); setAt(at + 1); }} aria-label="Step forward"><SkipForward size={18} /></button>
            <input id="proof-step" type="range" className="min-w-0 flex-1 accent-(--color-pen)" min={0} max={total - 1} value={at} aria-label="Position in the check" onChange={(e) => { setPlaying(false); setAt(+e.target.value); }} />
            <span className="w-24 shrink-0 text-right text-sm text-soft tabular-nums">Step {at + 1} of {total}</span>
          </div>
        </div>
      </div>
      <div className="grid min-h-48 content-start items-center gap-6 sm:grid-cols-[minmax(0,1fr)_auto]" aria-live="polite">
        <ol className="space-y-3">
          {sliding && <li className="text-soft">Comparing the quote with every place in the message…</li>}
          {trace.steps.slice(0, stepsShown).map((s) => (
            <li key={s.name} className="rise flex gap-3">
              <span className={`mt-0.5 grid size-7 shrink-0 place-items-center rounded-full text-dark ${s.ok ? "bg-m-yes" : trace.status === "unclear" || s.ok === null ? "bg-m-ask" : "bg-m-gap"}`}>{s.ok ? <Check size={17} aria-hidden /> : trace.status === "unclear" || s.ok === null ? <strong aria-hidden>?</strong> : <X size={17} aria-hidden />}</span>
              <span className="min-w-0 break-words"><strong className="block">{s.name}</strong>{s.text}</span></li>))}
        </ol>
        {finished && <p className={`stamp m-${tone} justify-self-start rounded-lg border-3 border-(--m) bg-(--m) px-5 py-2 font-head text-2xl font-bold text-dark`}>{word}{trace.excluded && ": not wanted"}</p>}
      </div>
    </div>
  );
}

export default function Proof({ analysis, selected, onSelect, canTry = true }) {
  const item = analysis.items.find((i) => i.id === selected?.id) ?? analysis.items[0];
  const source = analysis.sources[0];
  const [own, setOwn] = useState(null);
  const [shown, setShown] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!item || own) return;
    let live = true;
    api("/explain", { method: "POST", json: { analysis, item_id: item.id } })
      .then((trace) => live && (setShown({ trace, quote: item.evidence[0]?.quote ?? "" }), setError("")))
      .catch((e) => live && setError(e.message));
    return () => { live = false; };
  }, [analysis, item?.id, own]);

  async function tryOwn(e) {
    e.preventDefault(); setError("");
    const { label, quote } = Object.fromEntries(new FormData(e.target));
    try { const trace = await api("/try", { method: "POST", json: { text: source.content, label, quote } }); setOwn({ label, quote }); setShown({ trace, quote }); }
    catch (err) { setError(err.message); }
  }
  if (!item) return <p>There is nothing to check yet.</p>;

  return (
    <div className="space-y-5">
      <label className="block max-w-md"><span className="mb-1 block text-sm font-bold">Watch how this point was checked</span>
        <select id="proof-point" className="field min-h-11" value={own ? "" : item.id} onChange={(e) => { setOwn(null); onSelect(analysis.items.find((i) => i.id === e.target.value)); }}>
          {own && <option value="">Your test: {own.label}</option>}
          {["confirmed", "unclear", "missing"].map((s) => <optgroup key={s} label={END[s][0]}>{analysis.items.filter((i) => i.status === s).map((i) => <option key={i.id} value={i.id}>{i.label}{i.excluded ? " (not wanted)" : ""}</option>)}</optgroup>)}
        </select></label>
      {error && <p role="alert" className="font-bold text-gap">{error}</p>}
      {shown && <Player trace={shown.trace} quote={shown.quote} />}
      {canTry && source.type === "text" && (
        <form className="panel p-4 sm:p-5" onSubmit={tryOwn}>
          <h3 className="text-xl font-bold">Pretend to be the AI</h3>
          <p className="mb-3 text-soft">Suggest a point and its quote. Can you get a wrong one past the checks?</p>
          <div className="grid items-end gap-3 sm:grid-cols-[minmax(0,2fr)_minmax(0,3fr)_auto]">
            <label><span className="mb-1 block text-sm font-bold">Point</span><input id="try-label" name="label" className="field min-h-11" required minLength={2} maxLength={60} defaultValue="Online shop" /></label>
            <label><span className="mb-1 block text-sm font-bold">Quote</span><input id="try-quote" name="quote" className="field min-h-11" required minLength={2} maxLength={300} defaultValue="online shop with payments" /></label>
            <button className="btn btn-main">Check it</button></div>
        </form>)}
    </div>
  );
}
