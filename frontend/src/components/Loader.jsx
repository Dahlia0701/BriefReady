const LINES = [[22, 60, "--color-m-yes"], [38, 48, "--color-m-ask"], [54, 60, "--color-m-yes"], [70, 34, "--color-m-gap"]];

export default function Loader({ children }) {
  return (
    <div role="status" className="grid min-h-[70vh] place-content-center justify-items-center gap-6 p-6 text-center">
      <svg viewBox="0 0 100 96" className="loader w-32" aria-hidden>
        <rect x="8" y="4" width="84" height="88" rx="8" fill="var(--color-wash)" stroke="var(--color-line)" strokeWidth="2" />
        {LINES.map(([y, w]) => <rect key={y} x="20" y={y - 3} width={w} height="6" rx="3" fill="var(--color-line)" />)}
        {LINES.map(([y, w, color], n) => <rect key={y} className={`ink ink-${n}`} x="18" y={y - 5} width={w + 4} height="10" rx="3" fill={`var(${color})`} />)}
        <g className="pen"><path d="M0 0 L4 -8 L20 -24 L27 -17 L11 -1 L3 3 Z" fill="var(--color-ink)" /><path d="M0 0 L4 -8 L11 -1 L3 3 Z" fill="var(--color-pen)" /></g>
      </svg>
      <p className="font-head text-xl font-bold">{children}</p>
    </div>
  );
}
