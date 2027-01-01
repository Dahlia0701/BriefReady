export const TYPES = { website: "Website", app: "Mobile app", design: "Logo or design", video: "Video", event: "Event", other: "Something else" };
export const TBC = "To be confirmed";
export const FIRST_QUESTIONS = 5;

export const count = (a, status) => a.items.filter((i) => i.status === status).length;
const wanted = (a) => a.items.filter((i) => i.status === "confirmed" && !i.excluded);
const detail = (i) => {
  const value = i.value.trim();
  if (i.concept && i.concept !== "page_count" && !i.edited_by_user) return i.label;
  return value && value.toLowerCase() !== i.label.toLowerCase() ? `${i.label}: ${value}` : i.label;
};
const open = (i) => {
  if (i.status === "missing") return `${i.label}: ${TBC}`;
  const name = i.label.split(":")[0];
  const by = i.code === "speaker" ? "we suggested" : "client wrote";
  return i.category === "reference" ? `${i.label} (${i.value}): ${TBC}` : `${name}: ${TBC}${i.value ? ` (${by} “${i.value}”)` : ""}`;
};

export function briefSections(a) {
  const yes = wanted(a);
  const group = (...names) => yes.filter((i) => names.includes(i.category)).map(detail);
  const known = ["deliverable", "feature", "date", "budget", "responsibility", "style"];
  return [
    { title: "What will be delivered", lines: group("deliverable", "feature") },
    { title: "Not included", lines: a.items.filter((i) => i.excluded && i.status === "confirmed").map((i) => i.label) },
    { title: "Date and budget", lines: group("date", "budget") },
    { title: "Who provides what", lines: group("responsibility") },
    { title: "Style and other details", lines: [...group("style"), ...yes.filter((i) => !known.includes(i.category)).map(detail)] },
    { title: TBC, lines: a.items.filter((i) => i.status !== "confirmed").map(open), open: true },
  ].filter((s) => s.lines.length);
}

export const briefText = (a) =>
  a.brief_text || [a.title, `Project type: ${TYPES[a.project_type] ?? a.project_type}`, ...briefSections(a).map((s) => `\n${s.title}\n${s.lines.map((l) => `- ${l}`).join("\n")}`)].join("\n");

export const checklist = (a) => wanted(a).filter((i) => ["deliverable", "feature"].includes(i.category) || i.concept === "page_count" || i.key === "pages");
export const checklistText = (a) => `${a.title}: deliverables\n${checklist(a).map((i) => `[ ] ${detail(i)}`).join("\n")}`;

export const questionsText = (questions) =>
  `Hi! Before we start, I have a few questions about the project:\n\n${questions.map((q, n) => `${n + 1}. ${q.question}`).join("\n")}\n\nPlease reply with the same numbers. Thank you!`;

export const when = (iso) => new Date(iso).toLocaleString(undefined, { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
export const clock = (iso) => new Date(iso).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });

export function dayName(value) {
  const midnight = (d) => new Date(d).setHours(0, 0, 0, 0);
  const back = Math.round((midnight(new Date()) - midnight(value)) / 864e5);
  if (back === 0) return "Today";
  if (back === 1) return "Yesterday";
  return new Date(value).toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" });
}

export function ago(iso) {
  const minutes = Math.round((Date.now() - new Date(iso)) / 6e4);
  if (minutes < 1) return "Just now";
  if (minutes < 60) return `${minutes} min ago`;
  if (minutes < 1440) { const h = Math.floor(minutes / 60); return `${h} ${h === 1 ? "hour" : "hours"} ago`; }
  return new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short" });
}
