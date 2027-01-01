import { CalendarDays, FileQuestion, Globe, Palette, Search, Smartphone, Trash2, Video } from "lucide-react";
import { useState } from "react";
import { api } from "../api.js";
import Dialog from "../components/Dialog.jsx";
import Wait from "../components/Wait.jsx";
import { ago, TYPES, when } from "../text.js";
import { useLoad } from "../useLoad.js";

const ICONS = { website: Globe, app: Smartphone, design: Palette, video: Video, event: CalendarDays, other: FileQuestion };

function Marks({ brief, delay }) {
  const known = brief.unclear != null;
  const unclear = Number(brief.unclear ?? 0);
  const parts = [["confirmed", brief.confirmed, "confirmed"], ["unclear", unclear, "unclear"], ["missing", brief.total - brief.confirmed - unclear, known ? "missing" : "still open"]].filter((p) => p[1] > 0);
  return (
    <div className="mt-auto pt-5">
      <div className="flex h-3 gap-1" aria-hidden>{parts.map(([kind, n], i) => <span key={kind} className={`stroke stroke-draw m-${kind} p-0`} style={{ flexGrow: n, animationDelay: `${delay + i * 160}ms` }} />)}</div>
      <p className="mt-2 flex flex-wrap gap-x-4 text-sm">{parts.map(([kind, n, word]) => <span key={kind}><strong>{n}</strong> {word}</span>)}</p>
    </div>
  );
}

export default function HistoryPage({ open, go, say, onDeleted }) {
  const { data, error, load, set } = useLoad("/briefs");
  const [asking, setAsking] = useState(null);
  const [words, setWords] = useState("");

  async function openBrief(id) { try { open(await api(`/briefs/${id}`), id); } catch (e) { say(e.message); } }
  async function remove(brief) {
    setAsking(null);
    try { await api(`/briefs/${brief.id}`, { method: "DELETE" }); set(data.filter((b) => b.id !== brief.id)); onDeleted(brief.id); say("Brief deleted."); }
    catch (e) { say(e.message); }
  }
  const find = words.trim().toLowerCase();
  const shown = (data ?? []).filter((b) => `${b.title} ${b.preview ?? ""} ${TYPES[b.project_type]}`.toLowerCase().includes(find));

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-10 sm:px-6">
      <div className="mb-8 flex flex-wrap items-end gap-x-8 gap-y-5">
        <div className="flex-1 basis-72"><h1>Your history</h1><p className="mt-3 text-lg">Every request you check while signed in is kept here. Only you can open it.</p></div>
        {data?.length > 3 && <label className="relative w-full sm:w-72"><span className="sr-only">Search your history</span><Search size={18} aria-hidden className="absolute top-1/2 left-3 -translate-y-1/2 text-soft" /><input type="search" className="field min-h-11 pl-10" placeholder="Search your history" value={words} onChange={(e) => setWords(e.target.value)} /></label>}
      </div>
      {!data ? <Wait error={error} load={load} />
        : !data.length ? <div className="panel grid justify-items-start gap-4 p-8 sm:p-12"><p className="font-head text-2xl font-bold">Nothing here yet</p><p>Check your first client message and it will be saved here by itself.</p><button className="btn btn-main" onClick={() => go("new")}>Check a request</button></div>
        : !shown.length ? <p role="status">No brief matches “{words.trim()}”.</p>
        : <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{shown.map((b, n) => {
          const Icon = ICONS[b.project_type] ?? FileQuestion;
          return (
            <li key={b.id} className="sheet rise relative flex min-h-64 flex-col p-5" style={{ animationDelay: `${Math.min(n, 8) * 50}ms` }}>
              <div className="mb-4 flex items-center gap-2 text-sm text-soft"><Icon size={18} aria-hidden /><span>{TYPES[b.project_type]}</span><time className="ml-auto pr-8" dateTime={b.updated_at} title={when(b.updated_at)}>{ago(b.updated_at)}</time></div>
              <h2 className="text-xl leading-tight"><button className="line-clamp-2 text-left break-words after:absolute after:inset-0 after:rounded-[inherit]" onClick={() => openBrief(b.id)}>{b.title}</button></h2>
              {b.preview && <p className="mt-2 line-clamp-3 break-words text-soft">“{b.preview}”</p>}
              <Marks brief={b} delay={200 + Math.min(n, 8) * 50} />
              <button className="absolute top-2 right-2 z-10 grid size-11 place-items-center rounded-lg text-soft hover:text-gap" onClick={() => setAsking(b)} aria-label={`Delete ${b.title}`} title="Delete"><Trash2 size={18} /></button>
            </li>);
        })}</ul>}
      {asking && <Dialog title="Delete this brief?" onClose={() => setAsking(null)}><p className="mb-4 break-words">“{asking.title}” will be deleted. This cannot be undone.</p><button className="btn btn-main" onClick={() => remove(asking)}>Delete brief</button></Dialog>}
    </div>
  );
}
