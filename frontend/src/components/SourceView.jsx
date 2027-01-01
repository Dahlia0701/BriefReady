import { useEffect, useRef } from "react";
import { cut } from "../motion.js";

export default function SourceView({ analysis, selected, onSelect }) {
  const box = useRef();
  useEffect(() => {
    const mark = selected && box.current?.querySelector("[data-on=true]");
    if (!mark) return;
    const b = box.current;
    if (b.scrollHeight > b.clientHeight + 4) b.scrollTo({ top: mark.offsetTop - b.clientHeight / 3, behavior: "smooth" });
    else mark.scrollIntoView({ block: "center", behavior: "smooth" });
  }, [selected]);

  const text = (source, from, to) => {
    const spans = analysis.items.flatMap((i) => i.evidence.filter((e) => e.source_id === source.id).map((e) => ({ ...e, item: i })));
    return cut(from, to, spans).map((part) => {
      const words = source.content.slice(part.start, part.end);
      if (!part.spans.length) return words;
      const on = part.spans.some((s) => s.item.id === selected?.id);
      const next = part.spans[(part.spans.findIndex((s) => s.item.id === selected?.id) + 1) % part.spans.length].item;
      const tint = part.spans.some((s) => s.item.status === "unclear") ? "unclear" : "confirmed";
      return (
        <mark key={part.start} data-on={on} role="button" tabIndex={0} title={part.spans.map((s) => s.item.label).join(", ")}
          onClick={() => onSelect(next)} onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && (e.preventDefault(), onSelect(next))}
          style={{ animationDelay: `${Math.min(part.start * 6, 1200)}ms` }}
          className={`stroke stroke-draw m-${tint} cursor-pointer transition-shadow ${on ? "shadow-[0_0_0_3px_var(--color-paper),0_0_0_6px_var(--color-pen)]" : "hover:brightness-90"}`}>{words}</mark>
      );
    });
  };

  return (
    <div ref={box} data-words className="relative space-y-6 lg:max-h-[calc(100dvh-13rem)] lg:overflow-y-auto lg:p-2" tabIndex={0} aria-label="The client's original words">
      {analysis.sources.map((s) => (
        <section key={s.id}>
          <h3 className="mb-2 text-sm font-bold text-soft">{s.type === "image" ? `Note about ${s.name}` : s.name || "Client message"}</h3>
          {s.messages.length ? (
            <ol className="space-y-2">{s.messages.map((m) => (
              <li key={m.start} className={`max-w-[88%] rounded-lg px-3 py-2 whitespace-pre-wrap break-words ${m.is_client ? "bg-wash" : "ml-auto border border-line"}`}>
                <span className="block text-sm font-bold text-soft">{m.is_client ? "Client" : "You"}</span>{text(s, m.start, m.end)}</li>))}</ol>
          ) : <p className="text-lg leading-relaxed whitespace-pre-wrap break-words">{text(s, 0, s.content.length)}</p>}
        </section>
      ))}
    </div>
  );
}
