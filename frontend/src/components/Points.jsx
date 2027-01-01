import { AlertCircle, CheckCircle2, HelpCircle, Plus } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { count } from "../text.js";

const LOOK = {
  confirmed: { name: "Confirmed", Icon: CheckCircle2, color: "text-yes" },
  unclear: { name: "Unclear", Icon: HelpCircle, color: "text-ask" },
  missing: { name: "Missing", Icon: AlertCircle, color: "text-gap" },
};

const MARK = { all: "bg-ink text-paper", confirmed: "bg-m-yes text-dark", unclear: "bg-m-ask text-dark", missing: "bg-m-gap text-dark" };

function Editor({ item, onSave, onCancel }) {
  const [label, setLabel] = useState(item.label);
  const [value, setValue] = useState(item.status === "missing" ? "" : item.value);
  const [choice, setChoice] = useState(item.excluded ? "excluded" : item.status === "missing" ? "confirmed" : item.status);
  const id = `edit-${item.id || "new"}`;
  return (
    <form className="space-y-3 rounded-md bg-wash p-4" onSubmit={(e) => { e.preventDefault(); onSave({ label: label.trim(), value: value.trim(), status: choice === "excluded" ? "confirmed" : choice, excluded: choice === "excluded" }); }}>
      <label className="block"><span className="mb-1 block text-sm font-bold">Point</span><input className="field" required autoFocus maxLength={200} value={label} onChange={(e) => setLabel(e.target.value)} /></label>
      <label className="block"><span className="mb-1 block text-sm font-bold">Details</span><input className="field" maxLength={2000} value={value} onChange={(e) => setValue(e.target.value)} placeholder={item.status === "missing" ? "What was agreed?" : ""} /></label>
      <label className="block" htmlFor={id}><span className="mb-1 block text-sm font-bold">Status</span>
        <select id={id} className="field" value={choice} onChange={(e) => setChoice(e.target.value)}>
          <option value="confirmed">Confirmed by you</option><option value="excluded">Not wanted</option><option value="unclear">Unclear</option></select></label>
      <div className="flex gap-3"><button className="btn btn-main btn-small">Save point</button><button type="button" className="btn btn-small" onClick={onCancel}>Cancel</button></div>
    </form>
  );
}

function Point({ item, on, onSelect, onEdit, onRemove, onProof }) {
  const ref = useRef();
  const { name, Icon, color } = LOOK[item.status];
  const quote = item.evidence[0];
  const tag = item.added_by_user ? "Added by you" : item.edited_by_user ? "Edited by you" : "";
  useEffect(() => { if (on && !ref.current.contains(document.activeElement)) ref.current.scrollIntoView({ block: "nearest", behavior: "smooth" }); }, [on]);
  return (
    <li ref={ref} data-row-on={on} className={`-mx-3 rounded-lg px-3 py-4 transition-colors ${on ? "bg-wash" : ""}`}>
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <span key={item.status} className={`pop flex w-28 shrink-0 items-center gap-1.5 text-sm font-bold ${color}`}><Icon size={18} aria-hidden />{name}</span>
        <div className="min-w-0 flex-1 basis-52">
          <p className="font-bold break-words">{item.label}{item.excluded && <span className="font-normal"> (not wanted)</span>}
            {tag && <span className="ml-2 rounded-sm border border-ink/40 px-1.5 text-sm font-normal whitespace-nowrap">{tag}</span>}</p>
          {(item.added_by_user || item.edited_by_user) && item.value && <p className="break-words">{item.value}</p>}
          {item.evidence.map((e, n) => (
            <button key={n} onClick={() => onSelect(item)} aria-label={`Show in the message: ${e.quote}`} className="mt-1 block text-left break-words underline decoration-ink/30 underline-offset-4 hover:decoration-pen hover:decoration-2">
              {e.speaker && <span className="text-soft">{e.speaker === "Client" ? "Client: " : "You: "}</span>}“{e.quote}”</button>))}
          <p className="mt-1 text-sm text-soft">{item.reason}</p>
        </div>
        <div className="ml-auto flex gap-3 text-sm">
          {!item.added_by_user && <button className="min-h-9 underline underline-offset-4" onClick={onProof} aria-label={`See the proof for ${item.label}`}>Proof</button>}
          <button className="min-h-9 underline underline-offset-4" onClick={onEdit} aria-label={`${item.status === "missing" ? "Fill in" : "Edit"} ${item.label}`}>{item.status === "missing" ? "Fill in" : "Edit"}</button>
          <button className="min-h-9 underline underline-offset-4" onClick={onRemove} aria-label={`Remove ${item.label}`}>Remove</button>
        </div>
      </div>
      {!quote && item.status === "confirmed" && <span className="sr-only">No client quote. You added this.</span>}
    </li>
  );
}

export default function Points({ analysis, selected, onSelect, update, onProof }) {
  const [filter, setFilter] = useState("all");
  const [editing, setEditing] = useState(null);
  const shown = analysis.items.filter((i) => filter === "all" || i.status === filter);
  const filters = [["all", "All", analysis.items.length], ...Object.entries(LOOK).map(([id, l]) => [id, l.name, count(analysis, id)])];

  useEffect(() => { if (selected && filter !== "all" && selected.status !== filter) setFilter("all"); }, [selected]);

  function save(item, edit) {
    setEditing(null);
    const note = edit.status === "confirmed" ? "You marked this yourself." : "You marked this as open.";
    if (!item.id) update((a) => a.items.push({ ...item, ...edit, category: "feature", key: "features", added_by_user: true, reason: note, code: "user" }), "Point added.");
    else update((a) => {
      const i = a.items.find((x) => x.id === item.id);
      const changed = edit.status !== i.status || edit.excluded !== i.excluded;
      Object.assign(i, edit, { edited_by_user: true }, changed && { reason: note, code: "user" }, i.category === "missing" && { category: { deadline: "date", budget: "budget", content_owner: "responsibility", branding: "style" }[i.key] ?? "constraint" });
    }, "Point changed.");
  }
  const remove = (item) => update((a) => { a.items = a.items.filter((i) => i.id !== item.id); if (item.status === "missing") a.dismissed.push(item.key); }, `Removed “${item.label}”.`);

  return (
    <div>
      <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Filter points">
        {filters.map(([id, name, n]) => <button key={id} aria-pressed={filter === id} onClick={() => setFilter(id)}
          className={`flex min-h-11 items-center gap-2 rounded-full border px-4 transition-colors ${filter === id ? `border-transparent font-bold ${MARK[id]}` : "border-ink/30 hover:bg-ink/10"}`}>{id !== "all" && filter !== id && <span aria-hidden className={`size-2.5 rounded-full ${MARK[id]}`} />}{name} {n}</button>)}
      </div>
      {analysis.contradictions.length > 0 && filter !== "missing" && (
        <section className="rise mt-5 rounded-lg bg-gap-bg p-4"><h3 className="font-bold">These points do not fit together</h3>
          <ul className="mt-2 space-y-2">{analysis.contradictions.map((c) => <li key={c.title}><strong>{c.title}.</strong> {c.detail}</li>)}</ul></section>)}
      {analysis.leftovers?.length > 0 && filter !== "confirmed" && filter !== "missing" && (
        <section className="panel my-5 p-4 sm:p-5"><h3 className="text-xl font-bold">Not sorted yet</h3>
          <p className="text-soft">Our rules could not tell what these sentences mean. Please decide.</p>
          <ul className="mt-2 divide-y divide-line">{analysis.leftovers.map((e) => (
            <li key={`${e.source_id}-${e.start}`} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-3"><span className="min-w-0 flex-1 basis-60 break-words">“{e.quote}”</span>
              <button className="btn btn-small" onClick={() => update((a) => { a.items.push({ id: "", label: e.quote.slice(0, 80), value: e.quote, category: "other", key: "", concept: "", status: "unclear", excluded: false, evidence: [e], reason: "Our rules could not sort this sentence.", code: "unsorted", added_by_user: false, edited_by_user: false }); }, "Added as an unclear point.")}>Add as a point</button>
              <button className="min-h-9 text-sm underline underline-offset-4" onClick={() => update((a) => { a.leftovers = a.leftovers.filter((x) => x.start !== e.start || x.source_id !== e.source_id); }, "Sentence ignored.")}>Ignore</button></li>))}</ul></section>)}
      <ul className="mt-2 divide-y divide-line">
        {shown.map((i) => editing === i.id ? <li key={i.id} className="py-4"><Editor item={i} onCancel={() => setEditing(null)} onSave={(e) => save(i, e)} /></li>
          : <Point key={i.id} item={i} on={selected?.id === i.id} onSelect={onSelect} onEdit={() => setEditing(i.id)} onRemove={() => remove(i)} onProof={() => onProof(i)} />)}
        {!shown.length && <li className="py-6 text-soft">There are no {filter === "all" ? "" : `${LOOK[filter].name.toLowerCase()} `}points.</li>}
      </ul>
      {editing === "new" ? <Editor item={{ id: "", label: "", value: "", status: "confirmed", evidence: [] }} onCancel={() => setEditing(null)} onSave={(e) => save({ id: "", evidence: [], concept: "", edited_by_user: false }, e)} />
        : <button className="btn mt-2" onClick={() => setEditing("new")}><Plus size={18} aria-hidden />Add a point</button>}
    </div>
  );
}
