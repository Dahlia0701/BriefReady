import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "./api.js";

export const newDraft = (analysis = null, id = null) => ({ analysis, id, saved: !!id, key: `${Date.now()}-${Math.random()}` });

export function useAutosave(draft, setDraft, active) {
  const [failed, setFailed] = useState("");
  const latest = useRef(draft);
  const queue = useRef(Promise.resolve());
  latest.current = draft;

  const save = useCallback(() => {
    queue.current = queue.current.then(async () => {
      const { analysis, id, saved, key } = latest.current;
      if (!analysis || saved || !analysis.title.trim()) return;
      const create = () => api("/briefs", { method: "POST", json: analysis });
      try {
        const done = id ? await api(`/briefs/${id}`, { method: "PUT", json: analysis }).catch((e) => { if (e.status === 404) return create(); throw e; }) : await create();
        const settle = (d) => (d.key === key ? { ...d, id: done.id, saved: d.analysis === analysis } : d);
        latest.current = settle(latest.current);
        setDraft(settle);
        setFailed("");
      } catch (e) { setFailed(e.message); }
    });
  }, [setDraft]);

  useEffect(() => {
    if (!active || !draft.analysis || draft.saved) return;
    const timer = setTimeout(save, draft.id ? 1200 : 200);
    return () => clearTimeout(timer);
  }, [active, draft, save]);

  return { failed, save };
}
