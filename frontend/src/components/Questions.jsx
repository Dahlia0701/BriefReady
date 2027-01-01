import { useState } from "react";
import { FIRST_QUESTIONS, questionsText } from "../text.js";
import Copy from "./Copy.jsx";

export default function Questions({ analysis, onReply, busy }) {
  const [all, setAll] = useState(false);
  const [reply, setReply] = useState("");
  const list = all ? analysis.questions : analysis.questions.slice(0, FIRST_QUESTIONS);
  const more = analysis.questions.length - FIRST_QUESTIONS;
  return (
    <div className="space-y-6">
      {list.length ? (<>
        <p>Most important first. A wrong guess on question 1 would cause the most rework.</p>
        <ol className="space-y-4">{list.map((q, n) => (
          <li key={q.id} className="grid grid-cols-[2rem_minmax(0,1fr)]"><span className="text-lg font-bold">{n + 1}.</span>
            <div><p className="text-lg font-bold break-words">{q.question}</p><p className="text-soft">Why ask this? {q.reason}</p></div></li>))}</ol>
        <div className="flex flex-wrap gap-3"><Copy main text={questionsText(list)}>Copy {list.length === 1 ? "question" : `${list.length} questions`}</Copy>
          {more > 0 && <button className="btn" onClick={() => setAll(!all)}>{all ? "Show the first 5 only" : `Show ${more} more`}</button>}</div>
      </>) : <p>Everything is settled, so there is nothing left to ask.</p>}
      <form className="rounded-lg bg-wash p-4" onSubmit={async (e) => { e.preventDefault(); if (await onReply(reply)) setReply(""); }}>
        <label className="block"><span className="block text-lg font-bold">Did the client reply?</span>
          <span className="mb-2 block text-soft">Paste the answer. Numbered answers are matched to the questions above.</span>
          <textarea className="field min-h-28" maxLength={8000} required value={reply} onChange={(e) => setReply(e.target.value)} placeholder={"1. Home, menu and contact\n2. I will send the photos on 5 January"} /></label>
        <button className="btn btn-main mt-3" disabled={busy || !reply.trim()}>{busy ? <><span className="spinner" aria-hidden />Reading the reply…</> : "Update the brief"}</button>
      </form>
    </div>
  );
}
