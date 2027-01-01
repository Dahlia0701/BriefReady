import { MailCheck } from "lucide-react";
import { useState } from "react";
import { sendReset, signInWithGoogle, signInWithPassword } from "../auth.js";
import Dialog from "./Dialog.jsx";

const TITLES = { enter: "Sign in", create: "Create an account", forgot: "Forgot your username or password?", sent: "Check your email" };

function Field({ label, hint, ...props }) {
  return (
    <label className="block"><span className="mb-1 block font-bold">{label}</span>
      <input className="field" required autoCapitalize="none" spellCheck={false} {...props} />
      {hint && <span className="mt-1 block text-sm text-soft">{hint}</span>}</label>
  );
}

export default function SignIn({ google, local, onClose, onDone }) {
  const [view, setView] = useState("enter");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [email, setEmail] = useState("");
  const create = view === "create";
  const show = (next) => { setView(next); setError(""); setBusy(""); };

  async function run(name, work) {
    setBusy(name); setError("");
    try { await work(); } catch (e) { setError(e.message); setBusy(""); }
  }
  function submit(e) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.target));
    if (view === "forgot") run("form", async () => { await sendReset(f.email); setEmail(f.email); show("sent"); });
    else run("form", async () => onDone(await signInWithPassword({ create, ...f }), create));
  }
  const word = { enter: "Sign in", create: "Create account", forgot: "Email me a link" }[view];

  return (
    <Dialog title={TITLES[view]} onClose={onClose}>
      {view === "sent" ? (
        <div className="space-y-4">
          <MailCheck size={40} aria-hidden className="pop text-yes" />
          <p role="status">If <strong className="break-all">{email.trim()}</strong> has an account, we have sent a link to it. Open the link to choose a new password.</p>
          <p className="text-sm text-soft">It can take a few minutes. Please look in your spam folder too.</p>
          <button className="btn w-full" onClick={() => show("enter")}>Back to sign in</button>
        </div>
      ) : (<>
        <p className="mb-5">{view === "forgot" ? "Enter the email you signed up with. You can also sign in with that email instead of your username." : "Your briefs are saved to your account automatically, and only you can open them."}</p>
        {google && view !== "forgot" && <>
          <button className="btn w-full" disabled={!!busy} onClick={() => run("google", signInWithGoogle)}>{busy === "google" ? <><span className="spinner" aria-hidden />Opening Google…</> : "Continue with Google"}</button>
          <div className="my-5 flex items-center gap-3 text-sm text-soft"><span className="h-px flex-1 bg-line" />or<span className="h-px flex-1 bg-line" /></div>
        </>}
        <form key={view} onSubmit={submit} className="space-y-4">
          {view === "enter" && <Field label="Username or email" name="username" minLength={3} maxLength={254} autoComplete="username" />}
          {create && <Field label="Username" name="username" minLength={3} maxLength={20} pattern="[A-Za-z0-9_]+" title="Letters, numbers and _ only" autoComplete="username" hint="3 to 20 letters, numbers or _" />}
          {view !== "enter" && <Field label="Email" name="email" type="email" maxLength={254} autoComplete="email" hint={create ? "Used only to help you back in if you forget your username or password" : ""} />}
          {view !== "forgot" && <Field label="Password" name="password" type="password" minLength={create ? 8 : 1} maxLength={72} autoComplete={create ? "new-password" : "current-password"} hint={create ? "At least 8 characters" : ""} />}
          {error && <p role="alert" className="font-bold text-gap">{error}</p>}
          <button className="btn btn-main w-full" disabled={!!busy}>{busy === "form" ? <><span className="spinner" aria-hidden />Please wait…</> : word}</button>
        </form>
        <div className="mt-4 flex flex-wrap justify-between gap-x-6 gap-y-3">
          <button className="link" onClick={() => show(view === "enter" ? "create" : "enter")}>{view === "enter" ? "Create a new account" : "I already have an account"}</button>
          {view === "enter" && !local && <button className="link" onClick={() => show("forgot")}>Forgot username or password?</button>}
        </div>
        {local && <p className="mt-5 text-sm text-soft">Laptop mode: accounts stay on this computer. Google sign-in and password emails work after Supabase is set up. The username “admin” gets the admin view.</p>}
      </>)}
    </Dialog>
  );
}
