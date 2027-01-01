import { useState } from "react";
import { briefSections, briefText, checklist, checklistText, TYPES } from "../text.js";
import Copy from "./Copy.jsx";

export function Brief({ analysis, update }) {
  const [text, setText] = useState(null);
  if (text !== null) return (
    <div className="space-y-4">
      <label className="block"><span className="mb-1 block font-bold">Write the brief your way</span><textarea className="field min-h-[28rem]" maxLength={20000} value={text} onChange={(e) => setText(e.target.value)} /></label>
      <div className="flex flex-wrap gap-3"><button className="btn btn-main" onClick={() => { update((a) => { a.brief_text = text; }, "Brief changed."); setText(null); }}>Save text</button><button className="btn" onClick={() => setText(null)}>Cancel</button></div>
    </div>);
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-3"><Copy main text={briefText(analysis)}>Copy brief</Copy><button className="btn" onClick={() => setText(briefText(analysis))}>Edit text</button></div>
      {analysis.brief_text ? (<>
        <p className="rounded-md bg-ask-bg p-3">You rewrote this brief, so changes in Points no longer appear here. <button className="link" onClick={() => update((a) => { a.brief_text = ""; }, "Brief made again from the points.")}>Make it again from the points</button></p>
        <p className="whitespace-pre-wrap break-words">{analysis.brief_text}</p>
      </>) : (
        <article className="space-y-5"><header><h3 className="text-2xl font-bold break-words">{analysis.title}</h3><p className="text-soft">{TYPES[analysis.project_type]}</p></header>
          {briefSections(analysis).map((s) => <section key={s.title} className={s.open ? "rounded-lg bg-wash p-4" : ""}><h4 className="text-lg font-bold">{s.title}</h4>
            <ul className="mt-1 list-disc space-y-1 pl-5">{s.lines.map((l, n) => <li key={n} className="break-words">{l}</li>)}</ul></section>)}
        </article>)}
    </div>
  );
}

export function Checklist({ analysis }) {
  const items = checklist(analysis);
  const open = analysis.items.filter((i) => i.status !== "confirmed").length;
  if (!items.length) return <p>Nothing is confirmed yet, so there is no checklist. Send the questions to the client first.</p>;
  return (
    <div className="space-y-5">
      <p>Only confirmed deliverables are listed.{open > 0 && ` ${open} open points are left out until the client answers.`}</p>
      <ul className="divide-y divide-line">{items.map((i) => <li key={i.id} className="flex gap-3 py-3"><span aria-hidden className="mt-1 size-5 shrink-0 rounded-sm border-2 border-ink" />
        <div className="min-w-0"><p className="font-bold break-words">{i.label}</p>{(i.evidence[0] || i.value) && <p className="text-soft break-words">{i.evidence[0] ? `“${i.evidence[0].quote}”` : i.value}</p>}</div></li>)}</ul>
      <Copy main text={checklistText(analysis)}>Copy checklist</Copy>
    </div>
  );
}
