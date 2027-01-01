import { Moon, Sun } from "lucide-react";
import AccountMenu from "./AccountMenu.jsx";

export default function Header({ theme, setTheme, page, go, user, accounts, hasBrief, onSignIn, onSignOut }) {
  const links = [["new", "New brief"], hasBrief && ["review", "Current brief"]].filter(Boolean);
  return (
    <header className="border-b border-line bg-paper">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-1 px-4 py-2 sm:px-6">
        <button className="flex min-h-11 items-center gap-2 text-lg font-bold" onClick={() => go("new")}>
          <img src="/favicon.svg" alt="" className="size-8 rounded-md border border-line" />BriefReady
        </button>
        <div className="ml-auto flex items-center gap-3 text-sm sm:order-last">
          <button className="grid size-11 place-items-center rounded-full hover:bg-ink/10" onClick={() => setTheme(theme === "dark" ? "light" : "dark")} aria-label={theme === "dark" ? "Use the light theme" : "Use the dark theme"}>{theme === "dark" ? <Sun key="s" size={20} className="pop" /> : <Moon key="m" size={20} className="pop" />}</button>
          {user ? <AccountMenu user={user} page={page} go={go} onSignOut={onSignOut} />
            : accounts && accounts !== "off" ? <button className="btn" onClick={onSignIn}>Sign in</button> : null}
        </div>
        <nav aria-label="Pages" className="-mx-1 flex w-full overflow-x-auto sm:w-auto">
          {links.map(([id, name]) => (
            <button key={id} onClick={() => go(id)} aria-current={page === id ? "page" : undefined}
              className={`min-h-11 shrink-0 border-b-3 px-3 ${page === id ? "border-pen font-bold" : "border-transparent hover:border-ink/40"}`}>{name}</button>
          ))}
        </nav>
      </div>
    </header>
  );
}
