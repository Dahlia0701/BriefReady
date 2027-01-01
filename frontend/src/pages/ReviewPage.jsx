import { Check } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import { Brief, Checklist } from "../components/Brief.jsx";
import Proof from "../components/Proof.jsx";
import Ring from "../components/Ring.jsx";
import Thread from "../components/Thread.jsx";
import Points from "../components/Points.jsx";
import Questions from "../components/Questions.jsx";
import SourceView from "../components/SourceView.jsx";
import { count, TYPES } from "../text.js";

const TABS = [["points", "Points"], ["proof", "Proof"], ["questions", "Questions"], ["brief", "Brief"], ["checklist", "Checklist"]];
const WORD = { confirmed: "Confirmed", unclear: "Unclear", missing: "Missing" };

export default function ReviewPage({ draft, setDraft, user, canSave, autosave, askSignIn, say, go }) {
  const a = draft.analysis;
  const [tab, setTab] = useState("points");
  const [selected, setSelected] = useState(null);
  const [changes, setChanges] = useState([]);
  const [busy, setBusy] = useState("");
  const turn = useRef(0);
  const current = selected && a.items.find((i) => i.id === selected.id);

  async function update(change, message) {
    const before = a;
    const next = structuredClone(a);
    change(next);
    const mine = ++turn.current;
    const put = (analysis) => setDraft((d) => ({ ...d, analysis, saved: false }));
    put(next);
    if (message) say(message, () => { turn.current++; put(before); });
    try {
      const fresh = await api("/refresh", { method: "POST", json: next });
      if (mine === turn.current) put(fresh);
    } catch (e) { say(e.message); }
  }
  async function onReply(reply) {
    setBusy("reply");
    try {
      const done = await api("/reply", { method: "POST", json: { analysis: a, reply } });
      turn.current++;
      setDraft((d) => ({ ...d, analysis: done.analysis, saved: false }));
      setChanges(done.changes); setSelected(null); setTab("points"); scrollTo(0, 0);
      if (!done.changes.length) say("No new details were found in this reply.");
      return true;
    } catch (e) { say(e.message); return false; }
    finally { setBusy(""); }
  }
  useEffect(() => { document.title = `${a.title} | BriefReady`; return () => { document.title = "BriefReady"; }; }, [a.title]);

  const tabKey = (e, n) => { const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!step) return; const id = TABS[(n + step + TABS.length) % TABS.length][0]; setTab(id); document.getElementById(`tab-${id}`).focus(); };

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-4 border-b border-line pb-5">
        <Ring analysis={a} />
        <div className="min-w-0 flex-1 basis-48 sm:basis-72">
          <label className="sr-only" htmlFor="title">Brief title</label>
          <textarea id="title" rows={1} className="-ml-2 field-sizing-content w-full resize-none overflow-hidden rounded-md border border-transparent px-2 font-head text-2xl font-bold sm:text-4xl hover:border-ink/30" maxLength={120} value={a.title} onChange={(e) => { const title = e.target.value.replace(/\n/g, " "); setDraft((d) => ({ ...d, saved: false, analysis: { ...d.analysis, title } })); }} />
          <p className="text-lg">{count(a, "unclear")} unclear and {count(a, "missing")} missing</p>
        </div>
        <label className="w-44"><span className="mb-1 block text-sm font-bold">Project type</span><select id="review-type" className="field min-h-11" value={a.project_type} onChange={(e) => update((n) => { n.project_type = e.target.value; n.dismissed = []; })}>{Object.entries(TYPES).map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select></label>
        {canSave && (!user ? <button className="btn btn-main" onClick={askSignIn}>Sign in to save</button>
          : autosave.failed && !draft.saved ? <button className="btn" onClick={autosave.save} title={autosave.failed}>Not saved. Try again</button>
          : <p role="status" className="flex min-h-11 items-center gap-2 font-bold">{draft.saved ? <><Check key="ok" size={20} aria-hidden className="pop text-yes" /><span>Saved in <button className="underline underline-offset-4" onClick={() => go("history")}>History</button></span></> : <><span className="spinner" aria-hidden />Saving…</>}</p>)}
      </div>
      {(a.notice || a.rejected > 0) && <p className="mt-4 text-soft">{a.notice} {a.rejected > 0 && `${a.rejected} AI ${a.rejected === 1 ? "suggestion was" : "suggestions were"} thrown away because the quote was not in the message.`}</p>}
      {changes.length > 0 && <section className="rise mt-4 rounded-lg bg-yes-bg p-4" role="status"><div className="flex justify-between gap-4"><h2>What changed after the reply</h2><button className="link" onClick={() => setChanges([])}>Close</button></div>
        <ul className="mt-2 space-y-1">{changes.map((c, n) => <li key={n} className="rise break-words" style={{ animationDelay: `${150 + n * 120}ms` }}><strong>{c.label}:</strong> {c.before ? `${WORD[c.before]} → ` : "new, "}{WORD[c.after]}{c.excluded && " (not wanted)"}, “{c.quote}”</li>)}</ul></section>}

      <div className="mt-6 grid grid-cols-[minmax(0,1fr)] gap-x-10 gap-y-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <aside className="lg:sticky lg:top-4 lg:self-start"><h2>Client’s words</h2><p className="mt-1 mb-4 text-sm text-soft">Tap a highlight to see its point. <span className="stroke m-confirmed">Confirmed</span> <span className="stroke m-unclear">Unclear</span></p>
          <SourceView analysis={a} selected={current} onSelect={(i) => { setSelected(i); if (tab !== "proof") setTab("points"); }} /></aside>
        <section>
          <div role="tablist" aria-label="Brief views" className="mb-5 flex overflow-x-auto overflow-y-hidden border-b border-line [scrollbar-width:none]">
            {TABS.map(([id, name], n) => <button key={id} id={`tab-${id}`} role="tab" aria-selected={tab === id} aria-controls="panel" tabIndex={tab === id ? 0 : -1} onClick={() => setTab(id)} onKeyDown={(e) => tabKey(e, n)}
              className={`-mb-px min-h-12 shrink-0 border-b-4 px-3 sm:px-4 sm:text-lg ${tab === id ? "border-pen font-bold" : "border-transparent text-soft hover:text-ink"}`}>{name}</button>)}
          </div>
          <div key={tab} id="panel" className="rise" role="tabpanel" aria-labelledby={`tab-${tab}`}>
            {tab === "points" && <Points analysis={a} selected={current} onSelect={setSelected} update={update} onProof={(i) => { setSelected(i); setTab("proof"); }} />}
            {tab === "proof" && <Proof analysis={a} selected={current} onSelect={setSelected} />}
            {tab === "questions" && <Questions analysis={a} onReply={onReply} busy={busy === "reply"} />}
            {tab === "brief" && <Brief analysis={a} update={update} />}
            {tab === "checklist" && <Checklist analysis={a} />}
          </div>
        </section>
      </div>
      {tab === "points" && <Thread id={current?.id} />}
    </div>
  );
}
