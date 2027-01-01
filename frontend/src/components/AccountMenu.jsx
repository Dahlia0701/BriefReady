import { Activity, ChevronDown, FileText, LogOut } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import Avatar from "./Avatar.jsx";

export default function AccountMenu({ user, page, go, onSignOut }) {
  const [open, setOpen] = useState(false);
  const box = useRef();
  const button = useRef();

  useEffect(() => {
    if (!open) return;
    box.current.querySelector("[role=menuitem]").focus();
    const outside = (e) => { if (!box.current.contains(e.target)) setOpen(false); };
    document.addEventListener("pointerdown", outside);
    return () => document.removeEventListener("pointerdown", outside);
  }, [open]);

  function keys(e) {
    if (!open) return;
    if (e.key === "Escape") { setOpen(false); button.current.focus(); return; }
    if (e.key === "Tab") { setOpen(false); return; }
    const items = [...box.current.querySelectorAll("[role=menuitem]")];
    const at = items.indexOf(document.activeElement);
    const next = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: items.length - 1 }[e.key];
    if (next === undefined) return;
    e.preventDefault();
    items[(next + items.length) % items.length].focus();
  }
  const pick = (work) => () => { setOpen(false); work(); };
  const item = "flex min-h-12 w-full items-center gap-3 rounded-lg px-3 text-left text-base hover:bg-ink/10";

  return (
    <div ref={box} className="relative" onKeyDown={keys}>
      <button ref={button} aria-haspopup="menu" aria-expanded={open} aria-label={`Account of ${user.name}`} onClick={() => setOpen(!open)}
        className={`flex items-center gap-1 rounded-full p-0.5 pr-1.5 hover:bg-ink/10 ${open ? "bg-ink/10" : ""}`}>
        <span className={`rounded-full border-2 p-0.5 ${open ? "border-pen" : "border-line"}`}><Avatar name={user.name} photo={user.photo} className="size-9 text-lg" /></span>
        <ChevronDown size={16} aria-hidden className={`transition-transform ${open ? "rotate-180" : ""}`} />
      </button>
      {open && (
        <div className="unfold absolute top-full right-0 z-30 mt-2 w-72 max-w-[calc(100vw-2rem)] rounded-2xl border border-line bg-wash p-2 shadow-2xl">
          <div className="flex items-center gap-3 px-3 pt-3 pb-4">
            <Avatar name={user.name} photo={user.photo} className="size-12 text-2xl" />
            <div className="min-w-0"><p className="truncate font-head text-lg font-bold" title={user.name}>{user.name}</p><p className="text-sm text-soft">{user.how}</p></div>
          </div>
          <div role="menu" aria-label="Account" className="border-t border-line pt-2">
            <button role="menuitem" tabIndex={-1} className={`${item} ${page === "history" ? "font-bold" : ""}`} onClick={pick(() => go("history"))}><FileText size={20} aria-hidden className="text-yes" />History</button>
            <button role="menuitem" tabIndex={-1} className={`${item} ${page === "log" ? "font-bold" : ""}`} onClick={pick(() => go("log"))}><Activity size={20} aria-hidden className="text-ask" />Activity</button>
            <button role="menuitem" tabIndex={-1} className={`${item} mt-2`} onClick={pick(onSignOut)}><LogOut size={20} aria-hidden className="text-gap" />Sign out</button>
          </div>
        </div>)}
    </div>
  );
}
