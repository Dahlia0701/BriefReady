import { Check, Copy as Icon } from "lucide-react";
import { useState } from "react";

async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch { }
  const box = Object.assign(document.createElement("textarea"), { value: text });
  box.style.position = "fixed"; box.style.opacity = "0";
  document.body.append(box); box.select();
  const ok = document.execCommand("copy");
  box.remove();
  return ok;
}

export default function Copy({ text, children, main }) {
  const [state, setState] = useState("");
  return (
    <button className={`btn ${main ? "btn-main" : ""}`} onClick={async () => { setState((await copyText(text)) ? "Copied" : "Could not copy"); setTimeout(() => setState(""), 2000); }}>
      {state === "Copied" ? <Check size={18} aria-hidden /> : <Icon size={18} aria-hidden />}<span aria-live="polite">{state || children}</span>
    </button>
  );
}
