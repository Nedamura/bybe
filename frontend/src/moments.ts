// The "+10 XP" moment (DEC-042 item 6, Figma "SESSION — XP gained"): when a concept's lesson
// ends, Lino and a tilted yellow card with the teaching XP it earns pop up for a moment over the
// page. Click or Esc closes it early; it never blocks the page for long. People who ask for less
// motion see it without the animation.

import { el, staticUrl } from "./dom.js";

const SHOWN_FOR = 1900; // milliseconds on screen

/** Show "+<xp> XP" with Lino; resolves when it has gone. */
export function showXpMoment(xp: number, conceptTitle: string): Promise<void> {
  const moment = el(
    "div",
    { class: "xp-moment", attrs: { role: "status", "aria-live": "polite" } },
    el(
      "div",
      { class: "xp-moment__scene" },
      el(
        "div",
        { class: "xp-moment__lino" },
        el("img", { attrs: { src: staticUrl("lino/happy.svg"), width: "119", height: "161", alt: "" } }),
        el("span", { class: "xp-moment__spark xp-moment__spark--1", text: "✦", attrs: { "aria-hidden": "true" } }),
        el("span", { class: "xp-moment__spark xp-moment__spark--2", text: "✦", attrs: { "aria-hidden": "true" } }),
      ),
      el(
        "div",
        { class: "xp-moment__card" },
        el("strong", { class: "xp-moment__amount", text: `+${xp}` }),
        el("span", { class: "xp-moment__unit", text: "XP" }),
        el("span", { class: "xp-moment__burst", attrs: { "aria-hidden": "true" } }),
      ),
    ),
    el("span", { class: "visually-hidden", text: `${xp} XP for teaching ${conceptTitle}.` }),
  );
  document.body.append(moment);

  return new Promise((resolve) => {
    let done = false;
    const close = () => {
      if (done) return;
      done = true;
      window.clearTimeout(timer);
      document.removeEventListener("keydown", onKey);
      moment.classList.add("xp-moment--leaving");
      window.setTimeout(() => {
        moment.remove();
        resolve();
      }, 220);
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") close();
    };
    const timer = window.setTimeout(close, SHOWN_FOR);
    moment.addEventListener("click", close);
    document.addEventListener("keydown", onKey);
  });
}
