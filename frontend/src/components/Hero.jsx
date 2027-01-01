import { Pause, Play } from "lucide-react";
import { useState } from "react";
import demo from "../demo.json";
import { calm } from "../motion.js";
import Sorter from "./Sorter.jsx";

export default function Hero() {
  const [n, setN] = useState(0);
  const [paused, setPaused] = useState(calm);
  return (
    <section className="border-b border-line bg-wash">
      <div className="mx-auto grid max-w-7xl items-center gap-x-14 gap-y-8 px-4 py-10 sm:px-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] lg:py-14">
        <div>
          <h1>See what your client really said</h1>
          <p className="mt-4 max-w-prose text-lg">Paste a project request. BriefReady marks what is confirmed, what is unclear and what nobody has decided yet. It never fills gaps with guesses.</p>
          <a href="#new" className="btn btn-main mt-6 px-6 text-lg" onClick={(e) => { e.preventDefault(); document.getElementById("message")?.focus({ preventScroll: true }); document.getElementById("start").scrollIntoView({ behavior: "smooth", block: "start" }); }}>Check a request</a>
        </div>
        <div className="relative rounded-2xl border border-line bg-paper p-4 sm:p-6" role="img" aria-label="Example: words in a client message are highlighted and sorted into Confirmed, Unclear and Missing.">
          <div aria-hidden="true"><Sorter key={n} text={demo[n].text} points={demo[n].points} paused={paused} onDone={() => setN((n + 1) % demo.length)} textClass="min-h-32 pr-10 text-lg sm:min-h-24" trayClass="min-h-88 sm:min-h-60 lg:min-h-72 xl:min-h-60" /></div>
          <button className="absolute top-3 right-3 grid size-11 place-items-center rounded-full hover:bg-ink/10" onClick={() => setPaused(!paused)} aria-label={paused ? "Play the example" : "Pause the example"}>{paused ? <Play size={18} /> : <Pause size={18} />}</button>
        </div>
      </div>
    </section>
  );
}
