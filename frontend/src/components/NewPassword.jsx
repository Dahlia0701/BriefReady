import { useState } from "react";
import { setNewPassword } from "../auth.js";
import Dialog from "./Dialog.jsx";

export default function NewPassword({ onClose, onDone }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    const { password, again } = Object.fromEntries(new FormData(e.target));
    if (password !== again) { setError("The two passwords are not the same."); return; }
    setBusy(true); setError("");
    try { onDone(await setNewPassword(password)); } catch (err) { setError(err.message); setBusy(false); }
  }

  return (
    <Dialog title="Choose a new password" onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        {[["password", "New password"], ["again", "Type it again"]].map(([name, label]) => (
          <label key={name} className="block"><span className="mb-1 block font-bold">{label}</span>
            <input name={name} type="password" className="field" required minLength={8} maxLength={72} autoComplete="new-password" /></label>))}
        <p className="text-sm text-soft">At least 8 characters.</p>
        {error && <p role="alert" className="font-bold text-gap">{error}</p>}
        <button className="btn btn-main w-full" disabled={busy}>{busy ? <><span className="spinner" aria-hidden />Please wait…</> : "Save new password"}</button>
      </form>
    </Dialog>
  );
}
