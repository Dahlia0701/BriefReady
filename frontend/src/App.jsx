import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api.js";
import { signOut, startAuth } from "./auth.js";
import Header from "./components/Header.jsx";
import NewPassword from "./components/NewPassword.jsx";
import SignIn from "./components/SignIn.jsx";
import Loader from "./components/Loader.jsx";
import HistoryPage from "./pages/HistoryPage.jsx";
import InputPage from "./pages/InputPage.jsx";
import LogsPage from "./pages/LogsPage.jsx";
import ReviewPage from "./pages/ReviewPage.jsx";
import { newDraft, useAutosave } from "./useAutosave.js";

const PAGES = ["new", "review", "history", "log"];
const DRAFT = "briefready-draft";
const readDraft = () => { try { return JSON.parse(sessionStorage.getItem(DRAFT)); } catch { return null; } };
const pageFromUrl = () => { const p = location.hash.slice(1); return PAGES.includes(p) ? p : "new"; };

export default function App() {
  const [config, setConfig] = useState(null);
  const [failed, setFailed] = useState(false);
  const [user, setUser] = useState(null);
  const [page, setPage] = useState(pageFromUrl);
  const [draft, setDraft] = useState(() => readDraft() ?? newDraft());
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme || "dark");
  const [signIn, setSignIn] = useState(false);
  const [reset, setReset] = useState(false);
  const [google, setGoogle] = useState(false);
  const autosave = useAutosave(draft, setDraft, !!user);
  const [toast, setToast] = useState(null);
  const timer = useRef();

  const say = useCallback((text, undo) => {
    clearTimeout(timer.current);
    setToast({ text, undo });
    timer.current = setTimeout(() => setToast(null), undo ? 8000 : 4000);
  }, []);

  const go = useCallback((next) => { location.hash = next; setPage(next); scrollTo(0, 0); }, []);

  const load = useCallback(() => {
    setFailed(false);
    api("/config").then(async (c) => {
      const auth = await startAuth(c, setUser, () => setReset(true)).catch(() => ({ problem: "The sign-in service is not answering. You can still use guest mode." }));
      setGoogle(auth.google);
      setConfig(c);
      if (auth.problem) say(auth.problem);
      if (auth.returned) {
        api("/logs/sign-in", { method: "POST" }).catch(() => {});
        say("You are signed in.");
        if (readDraft()?.analysis) go("review");
      }
    }).catch(() => setFailed(true));
  }, [say, go]);
  useEffect(load, [load]);

  useEffect(() => {
    const change = () => setPage(pageFromUrl());
    addEventListener("hashchange", change);
    return () => removeEventListener("hashchange", change);
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem("briefready-theme", theme); } catch { }
  }, [theme]);

  useEffect(() => {
    try { draft.analysis ? sessionStorage.setItem(DRAFT, JSON.stringify(draft)) : sessionStorage.removeItem(DRAFT); } catch { }
  }, [draft]);

  async function leave() {
    await signOut();
    setUser(null);
    setDraft(newDraft());
    go("new");
    say("You are signed out.");
  }

  const needsUser = page === "history" || page === "log";
  const shown = page === "review" && !draft.analysis ? "new" : page;

  return (
    <div className="flex min-h-dvh flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-pen focus:p-3" onClick={(e) => { e.preventDefault(); document.getElementById("main").focus(); }}>Skip to content</a>
      <Header theme={theme} setTheme={setTheme} page={shown} go={go} user={user} accounts={config?.accounts} hasBrief={!!draft.analysis} onSignIn={() => setSignIn(true)} onSignOut={leave} />
      <main id="main" tabIndex={-1} className="flex-1 outline-none">
        {failed ? (
          <div className="page"><h1>We could not reach the server</h1><p className="my-4">It may be waking up, which can take about a minute.</p><button className="btn btn-main" onClick={load}>Try again</button></div>
        ) : !config ? (
          <Loader>Opening BriefReady</Loader>
        ) : needsUser && !user ? (
          <div className="page"><h1>Sign in to see this page</h1><p className="my-4 max-w-prose">Guests can make and copy briefs. With an account, every brief is kept in your history.</p>
            {config.accounts === "off" ? <p>Accounts are not set up on this server.</p> : <button className="btn btn-main" onClick={() => setSignIn(true)}>Sign in</button>}</div>
        ) : shown === "review" ? (
          <ReviewPage draft={draft} setDraft={setDraft} user={user} canSave={config.accounts !== "off"} autosave={autosave} askSignIn={() => setSignIn(true)} say={say} go={go} />
        ) : shown === "history" ? (
          <HistoryPage say={say} open={(analysis, id) => { setDraft(newDraft(analysis, id)); go("review"); }} go={go} onDeleted={(id) => draft.id === id && setDraft(newDraft())} />
        ) : shown === "log" ? <LogsPage />
        : <InputPage config={config} onDone={(analysis) => { setDraft(newDraft(analysis)); go("review"); }} />}
      </main>
      {reset && <NewPassword onClose={() => setReset(false)} onDone={(u) => { setUser(u); setReset(false); say(`Password changed. You are signed in as ${u.name}.`); }} />}
      {signIn && <SignIn google={google} local={config.accounts === "local"} onClose={() => setSignIn(false)} onDone={(u, created) => { setUser(u); setSignIn(false); api("/logs/sign-in", { method: "POST" }).catch(() => {}); say(created ? `Welcome, ${u.name}. Your account is ready.` : `Signed in as ${u.name}.`); }} />}
      <div aria-live="polite" className="fixed inset-x-4 bottom-4 z-40 flex justify-center">
        {toast && <div key={toast.text} className="rise flex items-center gap-4 rounded-md bg-solid px-4 py-3 text-onsolid shadow-lg">{toast.text}{toast.undo && <button className="font-bold underline" onClick={() => { toast.undo(); setToast(null); }}>Undo</button>}</div>}
      </div>
    </div>
  );
}
