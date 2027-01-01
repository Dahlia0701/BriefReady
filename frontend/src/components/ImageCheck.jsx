import { useState } from "react";
import { api } from "../api.js";
import Dialog from "./Dialog.jsx";

function toRows(text) {
  const rows = [];
  for (const line of text.split("\n")) {
    const m = line.match(/^([^:\n]{1,40}): (.+)$/);
    if (m) rows.push({ speaker: m[1].trim(), text: m[2] });
    else if (rows.length && line.trim()) rows.at(-1).text += `\n${line}`;
    else if (line.trim()) return [];
  }
  return new Set(rows.map((r) => r.speaker)).size > 1 ? rows : [];
}

export default function ImageCheck({ text, onText, onChat, onReference, onClose }) {
  const [file, setFile] = useState(null);
  const [note, setNote] = useState("");
  const [result, setResult] = useState(null);
  const [asChat, setAsChat] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function check(useAi) {
    const form = new FormData();
    form.append("file", file); form.append("note", note); form.append("request_text", text.slice(0, 12000)); form.append("use_ai", useAi);
    setBusy(true); setError("");
    try { const r = await api("/import/media", { method: "POST", form }); setResult(r); setAsChat(r.kind === "chat"); }
    catch (err) { setError(err.message); }
    setBusy(false);
  }

  return (
    <Dialog title="Add an image" onClose={onClose}>
      {!result ? (
        <form onSubmit={(e) => { e.preventDefault(); check(false); }} className="space-y-4">
          <p>Use a screenshot of a chat, or an example the client sent. We check what it can and cannot prove.</p>
          <label className="block"><span className="mb-1 block font-bold">Image (JPG, PNG, WebP or GIF, up to 5 MB)</span>
            <input type="file" required accept="image/png,image/jpeg,image/webp,image/gif" className="field" onChange={(e) => setFile(e.target.files[0])} /></label>
          <label className="block"><span className="mb-1 block font-bold">What did the client say about it? (optional)</span>
            <input className="field" maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} placeholder="For example: I want this animation" /></label>
          <p className="text-sm text-soft">The image is read on our own server and is not kept.</p>
          {error && <p role="alert" className="font-bold text-gap">{error}</p>}
          <button className="btn btn-main w-full" disabled={busy || !file}>{busy ? <><span className="spinner" aria-hidden />Checking the image…</> : "Check image"}</button>
        </form>
      ) : (
        <div className="space-y-4">
          <fieldset className="flex flex-wrap gap-4"><legend className="mb-1 font-bold">This image is</legend>
            {[[true, "a chat or message"], [false, "a design example"]].map(([v, name]) => <label key={name} className="flex min-h-11 items-center gap-2"><input type="radio" name="kind" className="size-5" checked={asChat === v} onChange={() => setAsChat(v)} />{name}</label>)}
          </fieldset>
          {result.warning && <p className="rounded-md bg-ask-bg p-3">{result.warning}</p>}
          {asChat ? (<>
            <label className="block"><span className="mb-1 block font-bold">Text we could read. Please correct it before you use it.</span>
              <textarea className="field min-h-40" value={result.text} onChange={(e) => setResult({ ...result, text: e.target.value })} placeholder="No text could be read. You can type it here." /></label>
            <button className="btn btn-main w-full" disabled={!result.text.trim()} onClick={() => { const rows = toRows(result.text.trim()); rows.length ? onChat(rows) : onText(result.text.trim()); }}>Use this text</button>
          </>) : (<>
            {result.colours.length > 0 ? <div><p className="mb-1 font-bold">Main colours</p><ul className="flex flex-wrap gap-3">{result.colours.map((c) => <li key={c.name} className="flex items-center gap-2"><span aria-hidden className="size-7 rounded-md border border-ink/30" style={{ background: c.hex }} />{c.name}</li>)}</ul></div>
              : result.description && <p>{result.description}</p>}
            <p className={`rounded-md p-3 ${result.relevant === false ? "bg-gap-bg" : result.relevant ? "bg-yes-bg" : "bg-ask-bg"}`}>
              <strong>{result.relevant === false ? "This may not belong to the project." : result.relevant ? "This fits the project." : "Please check this yourself."}</strong> {result.why}</p>
            {result.motion && <p className="rounded-md bg-ask-bg p-3">{result.motion}</p>}
            <p className="text-sm text-soft">An image never confirms a requirement. It is added as Unclear, with a question for the client.</p>
            <div className="flex flex-wrap gap-3">
              <button className={`btn ${result.relevant === false ? "" : "btn-main"}`} onClick={() => onReference({ name: result.name, note, description: result.description, relevant: true, moves: result.moves })}>Use as a reference</button>
              <button className="btn" onClick={onClose}>Leave it out</button>
            </div>
          </>)}
          {error && <p role="alert" className="font-bold text-gap">{error}</p>}
          {result.can_ask_ai && <div className="border-t border-line pt-4"><button className="btn w-full" disabled={busy} onClick={() => check(true)}>{busy ? <><span className="spinner" aria-hidden />Asking Gemini…</> : "Not right? Ask Gemini"}</button>
            <p className="mt-2 text-sm text-soft">This sends the image to Google. Do not use it for private pictures.</p></div>}
        </div>
      )}
    </Dialog>
  );
}
