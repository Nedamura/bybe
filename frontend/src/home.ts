// Home (step 7.3, screen brief 2): Lino with today's line, the stat strip, the main action, what
// Lino would plan next, and Mastery Points with the rank. Data: GET /api/me and
// POST /api/sessions/plan (a preview of the plan; it saves nothing and asks Gemini nothing).

import { get, post } from "./api.js";
import { startAppFrame } from "./app_frame.js";
import { el, fill, formatDay, staticUrl } from "./dom.js";
import { required } from "./forms.js";
import type { Account, LessonReason, Mastery, Plan, PlanSituation, Progress } from "./types.js";

startAppFrame();
void showHome();

async function showHome(): Promise<void> {
  const [account, plan] = await Promise.all([
    get<Account>("/api/me"),
    post<Plan>("/api/sessions/plan"),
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
  showNextUp(plan.data);
  showMastery(account.data.progress.mastery);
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
    mainButton("Teach Lino now", "/teach"),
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

const REASON_TAG: Record<LessonReason, { text: string; tag: string }> = {
  review: { text: "Review", tag: "tag--due" },
  new: { text: "New", tag: "tag--new" },
  practice: { text: "Practice", tag: "tag--practice" },
};

function showNextUp(plan: Plan): void {
  const card = required<HTMLElement>("[data-next-up]");
  const label = el("p", { class: "label card__label", text: "Next up" });
  const heading = (text: string) =>
    el("h2", { class: "card__title", text, attrs: { id: "next-up-heading" } });
  const body = (text: string) => el("p", { class: "card__text", text });

  switch (plan.situation) {
    case "empty_pool":
      fill(card, label, heading("Your Active Pool is empty"),
        body("Add a module from your Library so you and Lino can study together."));
      return;
    case "nothing_ticked":
      fill(card, label, heading("Nothing ticked yet"),
        body("Tick some concepts of a module in your Library so Lino has something to learn."));
      return;
    case "all_caught_up":
      fill(card, label, heading("You're all caught up"),
        plan.next_review_on
          ? body(`Next review: ${formatDay(plan.next_review_on)}.`)
          : body("No reviews are waiting."),
        body("You can still choose concepts to practise on the Teach page."));
      return;
    case "ready":
    case "catching_up":
    case "chosen":
      fill(
        card,
        label,
        heading(plan.situation === "catching_up" ? "Reviews first today" : "Lino's plan"),
        el("ul", { class: "plan-list" }, ...plan.lessons.map((lesson) => {
          const reason = REASON_TAG[lesson.reason];
          return el(
            "li",
            { class: "plan-list__item" },
            el(
              "span",
              { class: "plan-list__text" },
              el("strong", { text: lesson.concept_title }),
              el("span", { class: "plan-list__module", text: lesson.module_title }),
            ),
            el("span", { class: `tag ${reason.tag}`, text: reason.text }),
          );
        })),
        plan.overdue_count > 0
          ? body(`${plan.overdue_count} ${plan.overdue_count === 1 ? "review is" : "reviews are"} overdue.`)
          : null,
      );
      return;
  }
}

// ------------------------------------------------------------------ Mastery

function showMastery(mastery: Mastery): void {
  const card = required<HTMLElement>("[data-mastery]");
  const { rank, next_rank, rank_warning, mastery_points } = mastery;
  const nextText = next_rank
    ? `${next_rank.points_needed - mastery_points} more Mastery Points to ${next_rank.name}.`
    : "You've reached the top rank.";
  fill(
    card,
    el("p", { class: "label card__label", text: "Mastery" }),
    el("h2", { class: "card__title", text: rank.name, attrs: { id: "mastery-heading" } }),
    el("p", { class: "card__text" }, el("strong", { text: `${mastery_points} Mastery Points` })),
    el("p", { class: "card__text", text: nextText }),
    rank_warning
      ? el("p", {
          class: "card__note",
          // A gentle note, never a block (screen brief 2)
          text:
            `Earn ${Math.max(1, rank_warning.points_needed - mastery_points)} more Mastery Points ` +
            `by ${formatDay(rank_warning.drops_on)} to keep your rank.`,
        })
      : null,
  );
}
