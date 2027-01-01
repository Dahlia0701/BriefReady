import { useEffect, useRef } from "react";

export default function Dialog({ title, onClose, children }) {
  const ref = useRef();
  useEffect(() => { ref.current.showModal(); }, []);
  return (
    <dialog ref={ref} onClose={onClose} onClick={(e) => e.target === ref.current && ref.current.close()} aria-label={title}
      className="rise m-auto w-[min(30rem,calc(100vw-2rem))] rounded-lg border border-line bg-paper p-0 text-ink backdrop:bg-black/70">
      <div className="p-6">
        <div className="mb-4 flex items-start justify-between gap-4"><h2>{title}</h2><button className="link text-sm" type="button" onClick={() => ref.current.close()}>Close</button></div>
        {children}
      </div>
    </dialog>
  );
}
