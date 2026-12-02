// A finished session's results (step 7.8, screen brief 7, Figma "Session milestones"). Flask has
// put everything into the page (templates/_results.html); this shows it in order:
//   1. reveal   Lino's seatwork answers, one at a time ("Next answer"); "Skip the answers"
//   2. report   the Report Card; its Continue leads to the milestones, if any
//   3. moments  one full screen per milestone (Lino growing, Level up, Rank up, titles, the
//               daily streak), each with Continue; the last one goes Home
// Coming back to a finished session goes straight to the Report Card.

import { el, lino } from "./dom.js";
import { required } from "./forms.js";
import { goTo } from "./navigation.js";

const root = required<HTMLElement>("[data-results]");
const sessionId = root.dataset.sessionId ?? "";
const answers = [...root.querySelectorAll<HTMLElement>("[data-answer]")];
const moments = [...root.querySelectorAll<HTMLElement>("[data-moment]")];
const revealNext = required<HTMLButtonElement>("[data-reveal-next]", root);

let shownAnswers = 0;
let shownMoment = -1;

function showStage(stage: "reveal" | "report" | "moments"): void {
  for (const section of root.querySelectorAll<HTMLElement>("[data-stage]")) {
    section.hidden = section.dataset.stage !== stage;
  }
  window.scrollTo({ top: 0 });
}

// ------------------------------------------------------------------ 1. the reveal

function startReveal(): void {
  shownAnswers = 0;
  for (const answer of answers) answer.hidden = true;
  revealNext.textContent = answers.length > 0 ? `Show ${lino()}'s first answer` : "See the Report Card";
  showStage("reveal");
}

revealNext.addEventListener("click", () => {
  const next = answers[shownAnswers];
  if (next === undefined) {
    showReport();
    return;
  }
  next.hidden = false;
  next.classList.add("answer--new");
  shownAnswers += 1;
  revealNext.textContent = shownAnswers < answers.length ? "Next answer" : "See the Report Card";
  next.scrollIntoView({ block: "nearest", behavior: "smooth" });
});

// Skipping only skips the answers: the Report Card and the milestones still follow
required<HTMLButtonElement>("[data-skip]", root).addEventListener("click", showReport);

// ------------------------------------------------------------------ 2. the Report Card

function showReport(): void {
  const firstTime = !alreadyPlayed();
  showStage("report");
  remember();
  if (firstTime && !prefersLessMotion()) void playReport();
}

// ------------------------------------------------------------------ 2b. the Report Card's entrance

// The first time a Report Card is shown, it plays out like an old cartoon's results screen: the
// ticket slides in, each breakdown row draws out (its name, then the dotted line, then its value,
// big, rolling up to the number, before settling), the score's stars pulse one by one, and each
// session gain pops up in the middle of the screen, counts up, and flies into its ticket. A click
// or any key skips to the end. Without motion (or on a later visit) it simply shows.

const report = required<HTMLElement>(".report", root);
const notesSection = report.querySelector<HTMLElement>("[data-notes]");
if (notesSection) setUpNotes(notesSection);
const skipHint = root.querySelector<HTMLElement>("[data-skip-hint]");
let skipping = false;
const pendingWaits: Array<() => void> = [];

function prefersLessMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** Wait, unless the student skips (then at once). */
function wait(ms: number): Promise<void> {
  if (skipping) return Promise.resolve();
  return new Promise((resolve) => {
    const timer = window.setTimeout(resolve, ms);
    pendingWaits.push(() => {
      window.clearTimeout(timer);
      resolve();
    });
  });
}

/** Run an animation and wait for it (finished at once when skipping). */
function run(target: Element, frames: Keyframe[], options: KeyframeAnimationOptions): Promise<void> {
  const animation = target.animate(frames, { fill: "both", ...options });
  if (skipping) animation.finish();
  return animation.finished.then(() => undefined, () => undefined);
}

/** Roll every digit of the element's text up from 0, like the streak's counter. Other characters
 * stay as they are. The text is put back as plain text at the end. */
function roll(target: HTMLElement, duration: number): Promise<void> {
  const final = target.textContent ?? "";
  if (!/\d/.test(final)) return Promise.resolve();
  target.textContent = "";
  const rolling: Promise<void>[] = [];
  for (const character of final) {
    if (!/\d/.test(character)) {
      // The same box as a digit, so every character of the value lines up while it rolls
      target.append(el("span", { class: "roll", text: character, attrs: { "aria-hidden": "true" } }));
      continue;
    }
    const digit = Number(character);
    const strip = el("span", { class: "roll__strip" },
      ...Array.from({ length: digit + 1 }, (_, n) => el("span", { text: String(n) })));
    target.append(el("span", { class: "roll", attrs: { "aria-hidden": "true" } }, strip));
    rolling.push(run(strip, [{ transform: "translateY(0)" }, { transform: `translateY(-${digit * 1.25}em)` }],
      { duration, easing: "cubic-bezier(0.2, 1.15, 0.4, 1)" }));
  }
  return Promise.all(rolling).then(() => {
    target.textContent = final;
  });
}

function skip(): void {
  if (skipping) return;
  skipping = true;
  for (const animation of document.getAnimations()) animation.finish();
  for (const resolve of pendingWaits.splice(0)) resolve();
}

async function playReport(): Promise<void> {
  markPlayed();
  skipping = false;
  const rows = [...report.querySelectorAll<HTMLElement>(".report__row")];
  const stars = report.querySelector<HTMLElement>(".report__stars");
  const gainsLabel = report.querySelector<HTMLElement>(".report__gains-label");
  const tickets = report.querySelector<HTMLElement>(".report__tickets");
  const gains = [...report.querySelectorAll<HTMLElement>(".report__gain")];
  const notes = report.querySelector<HTMLElement>(".lino-notes");
  const actions = report.querySelector<HTMLElement>(".report__actions");
  const waiting = [...rows, stars, gainsLabel, notes, actions].filter((item): item is HTMLElement => item !== null);

  for (const item of waiting) item.dataset.pending = "";
  for (const gain of gains) gain.dataset.slot = ""; // an empty, dashed slot until its ticket lands
  tickets?.style.setProperty("--tickets-shown", "0");
  report.classList.add("report--playing");
  report.setAttribute("aria-busy", "true");
  if (skipHint) skipHint.hidden = false;
  document.addEventListener("pointerdown", skip);
  document.addEventListener("keydown", skip);

  // "REPORT CARD" wipes open from the centre; only when it is fully open does the ticket slide in
  // (scheduled together, so the ticket stays hidden during the wipe)
  const title = report.querySelector(".report__title");
  const WIPE = 820;
  if (title) {
    void run(title, [{ clipPath: "inset(0 50% 0 50%)" }, { clipPath: "inset(0 0% 0 0%)" }],
      { duration: WIPE, easing: "cubic-bezier(0.65, 0, 0.25, 1)" });
  }
  await run(required<HTMLElement>(".report__ticket-wrap", report),
    [{ opacity: 0, transform: "translateY(24px) scale(0.97)" }, { opacity: 1, transform: "none" }],
    { duration: 400, delay: title ? WIPE + 80 : 0, easing: "cubic-bezier(0.2, 1.2, 0.4, 1)" });

  for (const row of rows) await playRow(row);
  if (stars) await playStars(stars);
  if (gainsLabel) {
    delete gainsLabel.dataset.pending;
    await run(gainsLabel, [{ opacity: 0 }, { opacity: 1 }], { duration: 200 });
  }
  for (const [position, gain] of gains.entries()) await popGain(gain, tickets, position + 1);
  if (notes) await playNotes(notes);
  if (actions) {
    delete actions.dataset.pending;
    await run(actions, [{ opacity: 0, transform: "translateY(8px)" }, { opacity: 1, transform: "none" }], { duration: 300 });
  }

  // Whatever happened (played or skipped), end in the final state
  for (const item of waiting) delete item.dataset.pending;
  for (const gain of gains) delete gain.dataset.slot;
  tickets?.style.removeProperty("--tickets-shown");
  for (const leftover of document.querySelectorAll(".gain-pop, .gain-pop-backdrop")) leftover.remove();
  report.classList.remove("report--playing");
  report.removeAttribute("aria-busy");
  if (skipHint) skipHint.hidden = true;
  document.removeEventListener("pointerdown", skip);
  document.removeEventListener("keydown", skip);
}

/** The value pops up big and white, then settles into place in its own colour. */
function popValue(value: HTMLElement, delay: number, duration: number, scale: number): void {
  const colour = getComputedStyle(value).color;
  void run(value, [
    { opacity: 0, transform: `scale(${scale})`, color: "#ffffff" },
    { opacity: 1, transform: `scale(${scale})`, color: "#ffffff", offset: 0.12 },
    { opacity: 1, transform: `scale(${scale})`, color: "#ffffff", offset: 0.72 },
    { opacity: 1, transform: "scale(1)", color: colour },
  ], { duration, delay, easing: "ease-out" });
}

/** A breakdown row: the name draws out, the dotted line traces across, and the value appears big
 * and white, rolls up to its number, then settles into place in its own colour. */
async function playRow(row: HTMLElement): Promise<void> {
  const name = row.querySelector("dt");
  const value = row.querySelector<HTMLElement>("dd");
  // Every part is scheduled at once, with delays, so each stays hidden until its turn
  const LINE_AT = 135;
  const VALUE_AT = 295;
  if (name) void run(name, [{ clipPath: "inset(0 100% 0 0)" }, { clipPath: "inset(0 0 0 0)" }], { duration: 135, easing: "ease-out" });
  void run(row, [{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], { duration: 160, delay: LINE_AT, easing: "ease-out", pseudoElement: "::before" });
  if (value) popValue(value, VALUE_AT, 800, 2.2);
  // A concept's "+MP" (DEC-042 item 6) pops in just after its score settles
  const points = row.querySelector<HTMLElement>(".report__mp");
  if (points) {
    void run(points, [
      { opacity: 0, transform: "scale(0.3) rotate(-8deg)" },
      { opacity: 1, transform: "scale(1.25) rotate(3deg)", offset: 0.6 },
      { opacity: 1, transform: "scale(1) rotate(0deg)" },
    ], { duration: 360, delay: VALUE_AT + 520, easing: "ease-out" });
  }
  delete row.dataset.pending;
  await wait(VALUE_AT);
  if (value) void roll(value, 500);
  await wait(450); // the next row starts while this value settles
}

/** Lino's score: the bar slides in, each earned star stamps in large with a twist and a golden
 * glow, one at a time, then the whole bar flashes once. The score's text stays still. */
async function playStars(bar: HTMLElement): Promise<void> {
  const stars = [...bar.querySelectorAll<HTMLImageElement>(".report__star-row img")];
  for (const star of stars) void run(star, [{ opacity: 0 }, { opacity: 0 }], { duration: 1 }); // hidden until stamped
  void run(bar, [{ opacity: 0, transform: "translateX(-16px)" }, { opacity: 1, transform: "none" }], { duration: 260, easing: "ease-out" });
  delete bar.dataset.pending;
  await wait(420);
  for (const star of stars) {
    const earned = star.src.includes("star-filled");
    if (earned) {
      await run(star, [
        { opacity: 0, transform: "scale(3.2) rotate(-25deg)", filter: "drop-shadow(0 0 0 rgba(245, 200, 92, 0))" },
        { opacity: 1, transform: "scale(0.85) rotate(6deg)", filter: "drop-shadow(0 0 10px rgba(245, 200, 92, 0.95))", offset: 0.55 },
        { opacity: 1, transform: "scale(1.15) rotate(0deg)", filter: "drop-shadow(0 0 6px rgba(245, 200, 92, 0.7))", offset: 0.8 },
        { opacity: 1, transform: "scale(1)", filter: "drop-shadow(0 0 0 rgba(245, 200, 92, 0))" },
      ], { duration: 520, easing: "ease-out" });
      await wait(140);
    } else {
      await run(star, [{ opacity: 0, transform: "scale(0.6)" }, { opacity: 1, transform: "scale(1)" }], { duration: 200, easing: "ease-out" });
    }
  }
  await run(bar, [
    { boxShadow: "0 0 0 0 rgba(245, 200, 92, 0)" },
    { boxShadow: "0 0 0 3px rgba(245, 200, 92, 0.8)", offset: 0.35 },
    { boxShadow: "0 0 0 0 rgba(245, 200, 92, 0)" },
  ], { duration: 650, easing: "ease-out" });
  await wait(250);
}

/** A session gain: a ticket-shaped copy pops up big in the middle of the screen, its number counts
 * up, then it flies down into its slot, and the slot fills with its ticket. */
async function popGain(gain: HTMLElement, tickets: HTMLElement | null, shown: number): Promise<void> {
  const land = (): void => {
    delete gain.dataset.slot;
    tickets?.style.setProperty("--tickets-shown", String(shown));
  };
  if (skipping) {
    land();
    return;
  }
  const slot = gain.getBoundingClientRect();
  const copy = gain.cloneNode(true) as HTMLElement;
  delete copy.dataset.slot;
  copy.classList.add("gain-pop__ticket");
  const pop = el("div", { class: "gain-pop", attrs: { "aria-hidden": "true" } }, copy);
  const left = window.innerWidth / 2 - slot.width / 2;
  const top = window.innerHeight / 2 - slot.height / 2;
  Object.assign(pop.style, { width: `${slot.width}px`, height: `${slot.height}px`, left: `${left}px`, top: `${top}px` });
  const backdrop = el("div", { class: "gain-pop-backdrop", attrs: { "aria-hidden": "true" } });
  document.body.append(backdrop, pop);

  const big = Math.min(3, (window.innerWidth * 0.7) / slot.width);
  void run(backdrop, [{ opacity: 0 }, { opacity: 1 }], { duration: 250 });
  await run(pop, [
    { opacity: 0, transform: "scale(0.4) rotate(-4deg)" },
    { opacity: 1, transform: `scale(${big * 1.08}) rotate(1deg)`, offset: 0.7 },
    { opacity: 1, transform: `scale(${big})` },
  ], { duration: 360, easing: "ease-out" });
  const number = copy.querySelector<HTMLElement>("strong");
  if (number) await roll(number, 650);
  await wait(280);
  void run(backdrop, [{ opacity: 1 }, { opacity: 0 }], { duration: 380 });
  await run(pop, [
    { transform: `scale(${big})` },
    { transform: `translate(${slot.left - left}px, ${slot.top - top}px) scale(1)` },
  ], { duration: 420, easing: "cubic-bezier(0.3, 1.25, 0.5, 1)" });
  land();
  pop.remove();
  backdrop.remove();
  await run(gain, [{ transform: "scale(1.06)" }, { transform: "none" }], { duration: 180, easing: "ease-out" });
}

/** Lino's notes: the heading slides in, then the first card: a mistake is stamped in, a
 * concept's notes rise in line by line. The other cards wait until the student flips to them. */
async function playNotes(section: HTMLElement): Promise<void> {
  const label = section.querySelector<HTMLElement>(".lino-notes__label");
  const first = section.querySelector<HTMLElement>("[data-note]");
  const nav = section.querySelector<HTMLElement>("[data-notes-nav]");
  for (const part of [first, nav]) if (part) void run(part, [{ opacity: 0 }, { opacity: 0 }], { duration: 1 });
  if (label) void run(label, [{ opacity: 0, transform: "translateX(-14px)" }, { opacity: 1, transform: "none" }], { duration: 300, easing: "ease-out" });
  delete section.dataset.pending;
  await wait(320);
  if (first) {
    void run(first, [{ opacity: 1 }, { opacity: 1 }], { duration: 1 });
    if (first.classList.contains("mixed-up")) await playMixedUp(first);
    else await playNoteLines(first);
  }
  if (nav) await run(nav, [{ opacity: 0, transform: "translateY(6px)" }, { opacity: 1, transform: "none" }], { duration: 260, easing: "ease-out" });
}

/** A concept's notes: each line rises in, one after another. */
async function playNoteLines(card: HTMLElement): Promise<void> {
  const lines = [...card.children] as HTMLElement[];
  for (const line of lines) void run(line, [{ opacity: 0 }, { opacity: 0 }], { duration: 1 });
  for (const line of lines) {
    await run(line, [{ opacity: 0, transform: "translateY(8px)" }, { opacity: 1, transform: "none" }], { duration: 260, easing: "ease-out" });
    await wait(90);
  }
}

/** "Lino got mixed up": the heading stamps down like a rubber stamp, then the mistake slides in,
 * its "Your notes say" line flashing, and the closing note fades in. */
async function playMixedUp(card: HTMLElement): Promise<void> {
  const label = card.querySelector<HTMLElement>(".mixed-up__label");
  const lines = [...card.querySelectorAll<HTMLElement>(".mixed-up__concept, .mixed-up__line")];
  const note = card.querySelector<HTMLElement>(".mixed-up__note");
  for (const part of [...lines, note]) if (part) void run(part, [{ opacity: 0 }, { opacity: 0 }], { duration: 1 });
  if (label) {
    await run(label, [
      { opacity: 0, transform: "scale(2.6) rotate(-8deg)" },
      { opacity: 1, transform: "scale(0.94) rotate(-2deg)", offset: 0.65 },
      { opacity: 1, transform: "scale(1) rotate(0deg)" },
    ], { duration: 380, easing: "ease-in" });
    void run(card, [{ transform: "translateY(2px)" }, { transform: "none" }], { duration: 160 }); // the thud
  }
  for (const line of lines) {
    await run(line, [{ opacity: 0, transform: "translateX(-18px)" }, { opacity: 1, transform: "none" }], { duration: 260, easing: "ease-out" });
  }
  const notesLine = card.querySelector<HTMLElement>(".mixed-up__line--notes");
  if (notesLine) {
    void run(notesLine, [
      { backgroundColor: "rgba(255, 220, 189, 0)" },
      { backgroundColor: "rgba(255, 220, 189, 0.28)", offset: 0.3 },
      { backgroundColor: "rgba(255, 220, 189, 0)" },
    ], { duration: 700, easing: "ease-out" });
  }
  if (note) await run(note, [{ opacity: 0 }, { opacity: 1 }], { duration: 300 });
}

// ------------------------------------------------------------------ flipping through Lino's notes

/** Lino's notes as cards (2026-12-02): one at a time, moved with the arrows, the dots, the
 * keyboard's arrow keys, or a swipe. The track slides; every card is the same size. */
function setUpNotes(section: HTMLElement): void {
  const track = section.querySelector<HTMLElement>("[data-notes-track]");
  const viewport = section.querySelector<HTMLElement>(".lino-notes__viewport");
  const cards = [...section.querySelectorAll<HTMLElement>("[data-note]")];
  const dots = [...section.querySelectorAll<HTMLButtonElement>("[data-notes-dot]")];
  const count = section.querySelector<HTMLElement>("[data-notes-count]");
  if (!track || !viewport || cards.length < 2) return;
  let shown = 0;
  const seen = new Set<number>([0]);

  const show = (position: number) => {
    shown = (position + cards.length) % cards.length; // past the last card comes the first
    track.style.transform = `translateX(-${shown * 100}%)`;
    cards.forEach((card, place) => {
      card.toggleAttribute("inert", place !== shown); // only the card shown can be reached
      card.setAttribute("aria-hidden", String(place !== shown));
    });
    dots.forEach((dot, place) => {
      dot.classList.toggle("lino-notes__dot--on", place === shown);
      if (place === shown) dot.setAttribute("aria-current", "true");
      else dot.removeAttribute("aria-current");
    });
    if (count) count.textContent = `${shown + 1} / ${cards.length}`;
    const card = cards[shown];
    if (card && !seen.has(shown)) {
      seen.add(shown); // a mistake is stamped the first time it is shown
      if (card.classList.contains("mixed-up")) void playMixedUp(card);
    }
  };

  section.querySelector("[data-notes-prev]")?.addEventListener("click", () => show(shown - 1));
  section.querySelector("[data-notes-next]")?.addEventListener("click", () => show(shown + 1));
  dots.forEach((dot, place) => dot.addEventListener("click", () => show(place)));
  viewport.addEventListener("keydown", (event) => {
    if (event.key === "ArrowRight") show(shown + 1);
    else if (event.key === "ArrowLeft") show(shown - 1);
    else return;
    event.preventDefault();
  });
  // A swipe on a touchpad or touch screen: far enough sideways flips the card
  let startX: number | null = null;
  viewport.addEventListener("pointerdown", (event) => {
    startX = event.clientX;
  });
  viewport.addEventListener("pointerup", (event) => {
    if (startX === null) return;
    const moved = event.clientX - startX;
    startX = null;
    if (Math.abs(moved) > 40) show(shown + (moved < 0 ? 1 : -1));
  });
  show(0);
}

required<HTMLButtonElement>("[data-replay]", root).addEventListener("click", startReveal);
root.querySelector<HTMLButtonElement>("[data-to-moments]")?.addEventListener("click", () => {
  shownMoment = -1;
  showStage("moments");
  nextMoment();
});

// ------------------------------------------------------------------ 3. the milestones

const momentNext = root.querySelector<HTMLButtonElement>("[data-moment-next]");

function nextMoment(): void {
  shownMoment += 1;
  if (shownMoment >= moments.length) {
    goTo("/"); // after the last milestone, back Home (Figma "Session milestones")
    return;
  }
  moments.forEach((moment, position) => {
    moment.hidden = position !== shownMoment;
    moment.classList.toggle("milestone--new", position === shownMoment);
    // The streak's number starts at yesterday's and rolls up to today's
    moment.querySelector("[data-odometer]")?.classList.remove("odometer--rolled");
  });
  window.scrollTo({ top: 0 });
  momentNext?.focus();
  const odometer = moments[shownMoment]?.querySelector("[data-odometer]");
  if (odometer) {
    window.setTimeout(() => odometer.classList.add("odometer--rolled"), 600);
  }
}

momentNext?.addEventListener("click", nextMoment);

// ------------------------------------------------------------------ seen before?

// The browser remembers which finished sessions were already seen, so a refresh or a later
// visit opens the Report Card. Only a convenience: without storage, the reveal plays again.
const SEEN_KEY = `bybe.results-seen.${sessionId}`;

function remember(): void {
  try {
    window.localStorage.setItem(SEEN_KEY, "1");
  } catch {
    // storage blocked (for example a private window): nothing to do
  }
}

function alreadySeen(): boolean {
  try {
    return window.localStorage.getItem(SEEN_KEY) === "1";
  } catch {
    return false;
  }
}

// The Report Card's entrance plays once per session; later visits show it at once
const PLAYED_KEY = `bybe.report-played.${sessionId}`;

function markPlayed(): void {
  try {
    window.localStorage.setItem(PLAYED_KEY, "1");
  } catch {
    // storage blocked: the entrance may play again next time, which is harmless
  }
}

function alreadyPlayed(): boolean {
  try {
    return window.localStorage.getItem(PLAYED_KEY) === "1" || alreadySeen();
  } catch {
    return false;
  }
}

if (alreadySeen()) {
  showReport();
} else {
  startReveal();
}
