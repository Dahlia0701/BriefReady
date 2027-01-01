import { ImagePlus, MessageCircle, X } from "lucide-react";
import { useRef, useState } from "react";
import { api } from "../api.js";
import Hero from "../components/Hero.jsx";
import ImageCheck from "../components/ImageCheck.jsx";
import Loader from "../components/Loader.jsx";
import { TYPES } from "../text.js";

const SAMPLES = {
  "Bakery website": "Hi! Need a modern website for my bakery. Menu page and a contact form. Launch before 15 March. Keep it simple, maybe add a blog. We don't need login.",
  "One vague line": "Build a modern website quickly",
  "Clashing request": "I want a simple one page website for my coaching classes. It should have online payments, student login and a booking system. Budget is 15k. Finish by 10 February. Actually the deadline is 5 February.",
};
const LIMIT = 12000;

export default function InputPage({ config, onDone }) {
  const [text, setText] = useState("");
  const [type, setType] = useState("");
  const [chat, setChat] = useState(null);
  const [clients, setClients] = useState([]);
  const [references, setReferences] = useState([]);
  const [image, setImage] = useState(false);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [over, setOver] = useState(false);
  const picker = useRef();

  async function readChat(file) {
    if (!file) return;
    const form = new FormData(); form.append("file", file);
    setBusy("chat"); setError("");
    try { const c = await api("/import/whatsapp", { method: "POST", form }); setChat(c); setClients(c.people.length === 1 ? [c.people[0].name] : []); }
    catch (e) { setError(e.message); }
    setBusy(""); picker.current.value = "";
  }
  async function analyse(e) {
    e.preventDefault();
    setBusy("analyse"); setError("");
    const chosen = chat ? { chat: chat.rows.map(({ speaker, text: t }) => ({ speaker, text: t.slice(0, 8000) })), clients } : { text };
    scrollTo(0, 0);
    try {
      const [analysis] = await Promise.all([
        api("/analyze", { method: "POST", json: { ...chosen, references, project_type: type } }),
        new Promise((done) => setTimeout(done, 900)),
      ]);
      onDone(analysis);
    } catch (err) { setError(err.message); setBusy(""); }
  }
  const ready = chat ? clients.length > 0 : text.trim().length >= 5;

  if (busy === "analyse") return <Loader>Checking the message</Loader>;

  function drop(e) {
    e.preventDefault(); setOver(false);
    const file = e.dataTransfer.files[0];
    if (file && /\.(txt|zip)$/i.test(file.name)) readChat(file);
    else if (file) setError("Drop a WhatsApp .txt or .zip file here. Use Add an image for pictures.");
  }

  return (
    <>
    <Hero />
    <div className="page scroll-mt-4" id="start">
      <h2 className="text-3xl!">Check a request</h2>
      <form onSubmit={analyse} onDragOver={(e) => { if (e.dataTransfer.types.includes("Files")) { e.preventDefault(); setOver(true); } }} onDragLeave={() => setOver(false)} onDrop={drop} className={`panel mt-5 space-y-5 p-4 transition-shadow sm:p-6 ${over ? "shadow-[0_0_0_3px_var(--color-pen)]" : ""}`}>
        {chat ? (
          <fieldset className="rounded-lg border border-ink/40 p-4"><legend className="px-1 text-lg font-bold">Who is the client in this chat?</legend>
            <p className="text-soft">{chat.total} messages found. Your own suggestions are confirmed only if the client agreed to them.</p>
            {chat.people.map((p) => <label key={p.name} className="flex min-h-11 items-center gap-3"><input type="checkbox" className="size-5" checked={clients.includes(p.name)} onChange={(e) => setClients(e.target.checked ? [...clients, p.name] : clients.filter((c) => c !== p.name))} /><span className="break-words">{p.name} <span className="text-soft">({p.messages} {p.messages === 1 ? "message" : "messages"})</span></span></label>)}
            <button type="button" className="link mt-2" onClick={() => setChat(null)}>Remove chat and paste text instead</button></fieldset>
        ) : (
          <div><label htmlFor="message" className="mb-1 block text-lg font-bold">Client’s message</label>
            <textarea id="message" className="field min-h-56 p-4 text-lg" maxLength={LIMIT} value={text} onChange={(e) => setText(e.target.value)} placeholder="Paste the email or chat message here, or drop a WhatsApp export" />
            <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1"><span className="text-soft">Try a sample:</span>{Object.entries(SAMPLES).map(([name, s]) => <button key={name} type="button" className="link min-h-9" onClick={() => { setText(s); setError(""); }}>{name}</button>)}
              {text.length > LIMIT * 0.8 && <span className="ml-auto text-sm text-soft">{text.length} of {LIMIT} characters</span>}</div></div>
        )}
        {references.length > 0 && <ul className="space-y-2" aria-label="Reference images">{references.map((r, n) => <li key={n} className="flex items-center justify-between gap-3 rounded-md bg-paper px-3 py-2"><span className="min-w-0 break-words"><strong>{r.name}</strong>{r.note && ` “${r.note}”`}</span><button type="button" className="grid size-9 shrink-0 place-items-center" aria-label={`Remove ${r.name}`} onClick={() => setReferences(references.filter((_, i) => i !== n))}><X size={18} /></button></li>)}</ul>}
        <div className="flex flex-wrap items-end gap-3">
          <input ref={picker} id="chat-file" type="file" accept=".txt,.zip" className="sr-only" tabIndex={-1} aria-hidden onChange={(e) => readChat(e.target.files[0])} />
          <button type="button" className="btn" disabled={!!busy} onClick={() => picker.current.click()}><MessageCircle size={18} aria-hidden />{busy === "chat" ? <><span className="spinner" aria-hidden />Reading chat…</> : "Import WhatsApp chat"}</button>
          <button type="button" className="btn" disabled={references.length >= 5} onClick={() => setImage(true)}><ImagePlus size={18} aria-hidden />Add an image</button>
          <label className="w-full sm:ml-auto sm:w-52"><span className="mb-1 block text-sm font-bold">Project type</span><select id="type" className="field min-h-11" value={type} onChange={(e) => setType(e.target.value)}><option value="">Find it for me</option>{config.project_types.map((t) => <option key={t} value={t}>{TYPES[t] ?? t}</option>)}</select></label>
        </div>
        {error && <p role="alert" className="rounded-md bg-gap-bg p-3 font-bold">{error}</p>}
        <button className="btn btn-main min-h-13 w-full text-lg sm:w-auto sm:px-8" disabled={!ready || !!busy}>Check this request</button>
        {config.ai && <p className="text-sm text-soft">Sentences our rules cannot sort are sent to Google Gemini. Phone numbers and emails are hidden first.</p>}
      </form>
      {image && <ImageCheck text={text} onClose={() => setImage(false)} onText={(t) => { setChat(null); setText(`${text}\n${t}`.trim().slice(0, LIMIT)); setImage(false); }} onChat={(rows) => {
        const people = [...new Set(rows.map((r) => r.speaker))].map((name) => ({ name, messages: rows.filter((r) => r.speaker === name).length }));
        setChat({ people, rows, total: rows.length }); setClients(people.some((p) => p.name === "Left side") ? ["Left side"] : []); setImage(false);
      }} onReference={(r) => { setReferences([...references, r]); setImage(false); }} />}
    </div>
    </>
  );
}
