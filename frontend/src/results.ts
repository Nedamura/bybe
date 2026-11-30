// A finished session's results (step 7.8, screen brief 7, Figma "Session milestones"). Flask has
// put everything into the page (templates/_results.html); this shows it in order:
//   1. reveal   Lino's seatwork answers, one at a time ("Next answer"); "Skip the answers"
//   2. report   the Report Card; its Continue leads to the milestones, if any
//   3. moments  one full screen per milestone (Lino growing, Level up, Rank up, titles, the
//               daily streak), each with Continue; the last one goes Home
// Coming back to a finished session goes straight to the Report Card.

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
  revealNext.textContent = answers.length > 0 ? "Show Lino's first answer" : "See the Report Card";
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
  showStage("report");
  remember();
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

if (alreadySeen()) {
  showReport();
} else {
  startReveal();
}
