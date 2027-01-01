import { Circle, FilePen, Image, LogIn, MessageCircle, MessageSquareReply, Save, ScanSearch, Trash2 } from "lucide-react";
import Avatar from "../components/Avatar.jsx";
import Wait from "../components/Wait.jsx";
import { clock, dayName } from "../text.js";
import { useLoad } from "../useLoad.js";

const KINDS = {
  analysis: ["Checked a request", ScanSearch, "confirmed"],
  "client reply": ["Added a client reply", MessageSquareReply, "confirmed"],
  save: ["Saved a new brief", Save, "confirmed"],
  edit: ["Edited a brief", FilePen, "unclear"],
  "chat import": ["Imported a WhatsApp chat", MessageCircle, "unclear"],
  "image import": ["Added an image", Image, "unclear"],
  "sign in": ["Signed in", LogIn, "plain"],
  delete: ["Deleted a brief", Trash2, "missing"],
};
const NOTES = { ai: "Gemini helped with this one", basic: "Our own rules only", failed: "This did not work" };
const DAYS = 14;
const LIMIT = 200;
const dayKey = (d) => new Date(d).toDateString();

function Fortnight({ rows }) {
  const days = Array.from({ length: DAYS }, (_, n) => { const d = new Date(); d.setHours(12, 0, 0, 0); d.setDate(d.getDate() - (DAYS - 1 - n)); return d; });
  if (rows.length >= LIMIT && new Date(rows.at(-1).created_at) > days[0]) return null;
  const counts = days.map((d) => rows.filter((r) => dayKey(r.created_at) === dayKey(d)).length);
  const top = Math.max(...counts, 1);
  const total = counts.reduce((a, b) => a + b, 0);
  return (
    <div className="panel p-5 sm:p-6">
      <p><strong className="font-head text-2xl">{total}</strong> {total === 1 ? "action" : "actions"} in the last {DAYS} days</p>
      <ul className="mt-5 flex h-28 items-end gap-1.5 sm:gap-2">{days.map((d, n) => (
        <li key={n} className="flex h-full flex-1 flex-col justify-end gap-1 text-center text-xs text-soft" title={`${dayName(d)}: ${counts[n]}`}>
          <span className="sr-only">{dayName(d)}: {counts[n]} actions.</span>
          {counts[n] > 0 && <span aria-hidden className="text-ink">{counts[n]}</span>}
          <span aria-hidden className={`grow-up rounded-t-md ${counts[n] ? "bg-m-yes" : "bg-line"}`} style={{ height: counts[n] ? `${Math.max(10, (counts[n] / top) * 62)}%` : 4, animationDelay: `${n * 25}ms` }} />
          <span aria-hidden className={n === DAYS - 1 ? "font-bold text-ink" : ""}>{d.getDate()}</span>
        </li>))}</ul>
    </div>
  );
}

export default function LogsPage() {
  const { data, error, load } = useLoad("/logs");
  const groups = [];
  for (const r of data?.rows ?? []) {
    const key = dayKey(r.created_at);
    if (groups.at(-1)?.key !== key) groups.push({ key, rows: [] });
    groups.at(-1).rows.push(r);
  }
  return (
    <div className="page"><h1>Activity</h1>
      <p className="mt-3 mb-8 max-w-prose text-lg">{data?.admin ? "You are an admin, so you see everyone’s actions. You cannot open their briefs." : "What you did in BriefReady."} Client messages and files are never written here.</p>
      {!data ? <Wait error={error} load={load} /> : !data.rows.length ? <p>No activity yet.</p> : <>
        <Fortnight rows={data.rows} />
        {groups.map((g) => (
          <section key={g.key} className="mt-10"><h2 className="mb-4">{dayName(g.rows[0].created_at)}</h2>
            <ol className="trail">{g.rows.map((r, n) => {
              const [title, Icon, tone] = KINDS[r.action] ?? [r.action, Circle, "plain"];
              return (
                <li key={n} className="rise relative flex items-start gap-4 pb-6 last:pb-0" style={{ animationDelay: `${Math.min(n, 10) * 35}ms` }}>
                  <span aria-hidden className={`relative z-10 grid size-11 shrink-0 place-items-center rounded-full ${tone === "plain" ? "border border-line bg-wash text-ink" : `text-dark tone-${tone}`}`}><Icon size={20} /></span>
                  <div className="min-w-0 flex-1 pt-0.5"><p className="font-bold">{title}</p>
                    {NOTES[r.status] && <p className={`text-sm ${r.status === "failed" ? "text-gap" : "text-soft"}`}>{NOTES[r.status]}</p>}
                    {data.admin && <p className="mt-1 flex items-center gap-2 text-sm"><Avatar name={r.name || "?"} className="size-6 text-xs" /><span className="truncate">{r.name || "No name"}</span></p>}</div>
                  <time className="pt-0.5 text-sm whitespace-nowrap text-soft" dateTime={r.created_at}>{clock(r.created_at)}</time>
                </li>);
            })}</ol></section>))}
      </>}
    </div>
  );
}
