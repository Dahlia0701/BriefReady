import { useState } from "react";

const COLOURS = ["--color-m-yes", "--color-m-ask", "--color-m-gap"];

export default function Avatar({ name, photo, className = "size-10 text-lg" }) {
  const [broken, setBroken] = useState("");
  const shown = (name || "?").trim();
  if (photo && broken !== photo) return <img src={photo} alt="" referrerPolicy="no-referrer" onError={() => setBroken(photo)} className={`${className} shrink-0 rounded-full object-cover`} />;
  const pick = [...shown.toLowerCase()].reduce((sum, c) => sum + c.codePointAt(0), 0) % COLOURS.length;
  return <span aria-hidden className={`${className} grid shrink-0 place-items-center rounded-full font-head leading-none font-bold text-dark`} style={{ background: `var(${COLOURS[pick]})` }}>{[...shown][0].toUpperCase()}</span>;
}
