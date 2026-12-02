// Home (step 7.3, screen brief 2): Lino with today's line, the stat strip, the main action, and
// Next up: the module Lino would plan from, its progress, the lessons, and Start or Continue.
// Lino's memory (the rank and what he remembers) is rendered by Flask. Data: GET /api/me,
// GET /api/pool, and POST /api/sessions/plan (a preview; it saves nothing and asks Gemini nothing).

import { get, post } from "./api.js";
import { startAppFrame } from "./app_frame.js";
import { el, fill, formatDay, lino, staticUrl } from "./dom.js";
import { required, whileBusy } from "./forms.js";
import { lessonTag } from "./lessons.js";
import { goTo } from "./navigation.js";
import type {
  Account, Plan, PlannedLesson, PlanSituation, PoolModule, PoolSummary, Progress, TeachingSession,
} from "./types.js";

startAppFrame();
const nextCard = required<HTMLElement>("[data-next-up]");
const openSessionId = Number(nextCard.dataset.openSessionId) || null;
const openModuleId = Number(nextCard.dataset.openModuleId) || null;
showGreeting();
void fadeInWhenReady();

/** Home fades in part by part once its data has arrived, so no card appears half filled. If the
 * data is slow, it shows anyway after a moment. (The CSS: .home-loading and .home-ready.) */
async function fadeInWhenReady(): Promise<void> {
  const body = document.body;
  body.classList.add("home-loading");
  const ready = () => {
    body.classList.remove("home-loading");
    body.classList.add("home-ready");
  };
  const slow = window.setTimeout(ready, 2000);
  try {
    await showHome();
  } finally {
    window.clearTimeout(slow);
    ready();
  }
}

// ------------------------------------------------------------------ the greeting

const LAST_GREETING_KEY = "bybe.last-greeting";

/** A random greeting each visit, never the same one twice in a row. Some use the student's
 * name, some the duck's, and one the time of day. */
function showGreeting(): void {
  const heading = required<HTMLElement>("[data-greeting]");
  const name = heading.dataset.username ?? "";
  const hour = new Date().getHours();
  const timeOfDay = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
  const greetings = [
    `Hi, ${name}!`,
    `Welcome back, ${name}!`,
    `Hey there, ${name}!`,
    `${timeOfDay}, ${name}!`,
    "Good to see you!",
    "Ready to teach?",
    "Quack! You're back!",
    `${lino()} missed you!`,
    "Let's learn something!",
    "Hello again!",
  ];
  let last = -1;
  try {
    last = Number(sessionStorage.getItem(LAST_GREETING_KEY) ?? -1);
  } catch {
    // Storage can be blocked; a repeat now and then is fine
  }
  let pick = Math.floor(Math.random() * greetings.length);
  if (pick === last) pick = (pick + 1) % greetings.length;
  heading.textContent = greetings[pick];
  try {
    sessionStorage.setItem(LAST_GREETING_KEY, String(pick));
  } catch {
    // As above
  }
}

// ------------------------------------------------------------------ the page's data

async function showHome(): Promise<void> {
  const [account, plan, pool] = await Promise.all([
    get<Account>("/api/me"),
    post<Plan>("/api/sessions/plan"),
    get<PoolSummary>("/api/pool"),
  ]);
  if (!account.ok) {
    showProblem(account.error.message);
    return;
  }
  if (!plan.ok) {
    showProblem(plan.error.message);
    return;
  }
  showLino(account.data, plan.data.situation, plan.data.lino_line);
  showStats(account.data.progress);
  showActions(plan.data.situation);
  showNextUp(plan.data, pool.ok ? pool.data : null);
}

function showProblem(message: string): void {
  const problem = required<HTMLElement>("[data-page-problem]");
  problem.textContent = message;
  problem.hidden = false;
}

// ------------------------------------------------------------------ Lino and today's line

/** Lino's face for each situation. The moods are wired to more events in step 7.10. */
const MOOD: Record<PlanSituation, string> = {
  ready: "happy",
  chosen: "happy",
  all_caught_up: "happy",
  catching_up: "thinking",
  empty_pool: "curious",
  nothing_ticked: "curious",
};

function showLino(account: Account, situation: PlanSituation, line: string): void {
  const image = required<HTMLImageElement>("[data-lino-image]");
  const egg = account.progress.lino_stage === "egg";
  image.src = staticUrl(`lino/${egg ? "egg" : MOOD[situation]}.svg`);
  // The egg drawing has its own proportions; keep each drawing's real width and height.
  image.width = egg ? 104 : 119;
  image.height = egg ? 132 : 161;
  image.alt = egg ? `${account.lino.name}, still an egg` : account.lino.name;
  required<HTMLElement>("[data-lino-name]").textContent = account.lino.name;
  required<HTMLElement>("[data-lino-line]").textContent = `“${line}”`;
}

// ------------------------------------------------------------------ the stat strip

function showStats(progress: Progress): void {
  const strip = required<HTMLElement>("[data-stats]");
  const { level, streak, mastery } = progress;
  const share = level.xp_for_next_level > 0 ? level.xp_into_level / level.xp_for_next_level : 0;
  const percent = Math.max(0, Math.min(100, Math.round(share * 100)));

  fill(
    strip,
    el(
      "span",
      { class: "stat" },
      el("span", { text: "🔥", attrs: { "aria-hidden": "true" } }),
      el("strong", { text: streak.days > 0 ? `${streak.days}-day streak` : "No streak yet" }),
    ),
    el(
      "span",
      { class: "stat" },
      el("span", { class: "stat__label", text: "Rank" }),
      el("span", { class: "pill pill--square", text: mastery.rank.name }),
    ),
    el(
      "span",
      { class: "stat" },
      el("span", { class: "stat__label", text: "Level" }),
      el("span", { class: "pill pill--orange", text: `Lvl ${level.level}` }),
    ),
    el(
      "span",
      { class: "stat" },
      el("strong", { text: `${level.xp_into_level} / ${level.xp_for_next_level} XP` }),
      el(
        "span",
        {
          class: "xp-bar",
          attrs: {
            role: "progressbar",
            "aria-label": `XP towards level ${level.level + 1}`,
            "aria-valuemin": "0",
            "aria-valuemax": String(level.xp_for_next_level),
            "aria-valuenow": String(level.xp_into_level),
          },
        },
        el("span", { class: "xp-bar__fill", attrs: { style: `width: ${percent}%` } }),
      ),
    ),
  );
  strip.hidden = false;
}

// ------------------------------------------------------------------ the main action

function showActions(situation: PlanSituation): void {
  const actions = required<HTMLElement>("[data-actions]");
  const needsLibrary = situation === "empty_pool" || situation === "nothing_ticked";
  if (needsLibrary) {
    fill(actions, mainButton("Open Library", "/library"));
    return;
  }
  fill(
    actions,
    mainButton(`Teach ${lino()} now`, "/teach"),
    el("a", { class: "text-link", attrs: { href: "/library" }, text: "Open Library →" }),
  );
}

function mainButton(label: string, href: string): HTMLAnchorElement {
  return el(
    "a",
    { class: "button button--large", attrs: { href } },
    label,
    el("img", {
      attrs: { src: staticUrl("icons/arrow-right.svg"), width: "20", height: "20", alt: "" },
    }),
  );
}

// ------------------------------------------------------------------ Next up

function showNextUp(plan: Plan, pool: PoolSummary | null): void {
  const label = el("p", { class: "label card__label", text: "Next up" });
  const heading = (text: string) =>
    el("h2", { class: "next-card__title", text, attrs: { id: "next-up-heading" } });
  const body = (text: string) => el("p", { class: "card__text", text });
  const foot = (action: HTMLElement) => el("div", { class: "next-card__foot" }, action);
  const link = (text: string, href: string) => el("a", { class: "button", attrs: { href }, text });

  switch (plan.situation) {
    case "empty_pool":
      fill(nextCard, label, heading("Nothing in Studying Now yet"),
        body(`Add a module from your Library so you and ${lino()} can study together.`),
        foot(link("Open Library", "/library")));
      return;
    case "nothing_ticked":
      fill(nextCard, label, heading("Nothing ticked yet"),
        body(`Tick some concepts of a module in your Library so ${lino()} has something to learn.`),
        foot(link("Open Library", "/library")));
      return;
    case "all_caught_up":
      fill(nextCard, label, heading("You're all caught up"),
        plan.next_review_on
          ? body(`Next review: ${formatDay(plan.next_review_on)}.`)
          : body("No reviews are waiting."),
        body("You can still choose concepts to practise."),
        foot(link("Practise on Teach", "/teach")));
      return;
    case "ready":
    case "catching_up":
    case "chosen": {
      // The module Lino would plan from (DEC-037), how far he has got through it, and his lessons
      const module = pool?.modules.find((found) => found.id === plan.module?.id);
      fill(
        nextCard,
        label,
        heading(plan.module ? plan.module.title : `${lino()}'s plan`),
        module ? moduleProgress(module) : null,
        plan.situation === "catching_up" ? body("Reviews first today.") : null,
        el("ol", { class: "next-lessons" }, ...plan.lessons.map(lessonRow)),
        plan.overdue_count > 0
          ? body(`${plan.overdue_count} ${plan.overdue_count === 1 ? "review is" : "reviews are"} overdue.`)
          : null,
        foot(startButton(plan)),
      );
      return;
    }
  }
}

/** "4 of 9 introduced", with a bar, as on the Teach page's module cards. */
function moduleProgress(module: PoolModule): HTMLElement {
  const { introduced_count: introduced, included_count: included } = module;
  const percent = included > 0 ? Math.round((introduced / included) * 100) : 0;
  return el(
    "div",
    { class: "next-card__progress" },
    el(
      "div",
      {
        class: "progress-bar",
        attrs: {
          role: "progressbar",
          "aria-label": `Concepts introduced in ${module.title}`,
          "aria-valuemin": "0",
          "aria-valuemax": String(included),
          "aria-valuenow": String(introduced),
        },
      },
      el("span", { class: "progress-bar__fill", attrs: { style: `width: ${percent}%` } }),
    ),
    el("span", { class: "next-card__count", text: `${introduced} of ${included} introduced` }),
  );
}

/** A planned lesson as a numbered row: 01, the concept, and its tag. */
function lessonRow(lesson: PlannedLesson, index: number): HTMLLIElement {
  return el(
    "li",
    { class: "next-lessons__item" },
    el("span", {
      class: "next-lessons__number",
      text: String(index + 1).padStart(2, "0"),
      attrs: { "aria-hidden": "true" },
    }),
    el("span", { class: "next-lessons__title", text: lesson.concept_title }),
    lessonTag(lesson),
  );
}

/** Continue the unfinished session about this module, or start this plan's session (POST
 * /api/sessions with the module, the same as Start on the Teach page). */
function startButton(plan: Plan): HTMLElement {
  if (!plan.module) return el("a", { class: "button", attrs: { href: "/teach" }, text: "Go to Teach" });
  if (openSessionId !== null && plan.module.id === openModuleId) {
    return el("a", {
      class: "button",
      attrs: { href: `/session/${openSessionId}` },
      text: "Continue your session",
    });
  }
  const moduleId = plan.module.id;
  const start = el("button", {
    class: "button",
    text: "Start this session",
    attrs: { type: "button", "data-busy-text": "Getting your session ready…" },
  });
  start.addEventListener("click", () => void whileBusy(start, async () => {
    const result = await post<TeachingSession>("/api/sessions", { module_id: moduleId });
    if (!result.ok) {
      showProblem(result.error.message);
      return;
    }
    goTo(`/session/${result.data.id}`);
  }));
  return start;
}
