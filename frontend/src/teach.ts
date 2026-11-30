// Teach (step 7.5): Lino's line, the lessons he would plan, and the two ways to start a session.
// "Start session" saves a new session with a fresh plan (POST /api/sessions, no Gemini) and opens
// its page, which shows the plan (screen brief 5).

import { post } from "./api.js";
import { startAppFrame } from "./app_frame.js";
import { el, fill, formatDay, staticUrl } from "./dom.js";
import { required, whileBusy } from "./forms.js";
import { planRow } from "./lessons.js";
import { goTo } from "./navigation.js";
import type { Plan, PlanSituation, TeachingSession } from "./types.js";

startAppFrame();
const card = required<HTMLElement>("[data-plan]");
const actions = required<HTMLElement>("[data-actions]");
const pageProblem = required<HTMLElement>("[data-page-problem]");

const MOOD: Record<PlanSituation, string> = {
  ready: "happy",
  chosen: "happy",
  all_caught_up: "happy",
  catching_up: "thinking",
  empty_pool: "curious",
  nothing_ticked: "curious",
};

void showTeach();

async function showTeach(): Promise<void> {
  const result = await post<Plan>("/api/sessions/plan");
  if (!result.ok) {
    showProblem(result.error.message);
    fill(card);
    return;
  }
  const plan = result.data;
  required<HTMLImageElement>("[data-lino-image]").src = staticUrl(`lino/${MOOD[plan.situation]}.svg`);
  required<HTMLElement>("[data-lino-line]").textContent = plan.lino_line;
  showPlan(plan);
  showActions(plan);
}

function showProblem(message: string): void {
  pageProblem.textContent = message;
  pageProblem.hidden = false;
}

function showPlan(plan: Plan): void {
  const label = el("p", { class: "label card__label", text: "Next session" });
  const heading = (text: string) =>
    el("h2", { class: "card__title", text, attrs: { id: "plan-heading" } });
  const body = (text: string) => el("p", { class: "card__text", text });

  if (plan.lessons.length > 0) {
    fill(
      card,
      label,
      heading(
        plan.situation === "catching_up"
          ? `Reviews first: ${plan.overdue_count} are overdue`
          : `Lino plans ${plan.lessons.length} ${plan.lessons.length === 1 ? "lesson" : "lessons"}`,
      ),
      el("ul", { class: "plan-list" }, ...plan.lessons.map(planRow)),
    );
    return;
  }
  switch (plan.situation) {
    case "empty_pool":
      fill(card, label, heading("Your Active Pool is empty"),
        body("Add a module from your Library so you and Lino can study together."));
      return;
    case "nothing_ticked":
      fill(card, label, heading("Nothing ticked yet"),
        body("Tick some concepts of a pool module in your Library so Lino has something to learn."));
      return;
    default:
      fill(card, label, heading("You're all caught up"),
        body(plan.next_review_on
          ? `Next review: ${formatDay(plan.next_review_on)}. You can still choose concepts to practise.`
          : "You can still choose concepts to practise."));
  }
}

function showActions(plan: Plan): void {
  const choose = el("a", {
    class: "text-link",
    attrs: { href: "/teach/choose" },
    text: "Choose what to teach →",
  });
  if (plan.situation === "empty_pool" || plan.situation === "nothing_ticked") {
    fill(actions, el("a", { class: "button button--large", attrs: { href: "/library" }, text: "Open Library" }));
    return;
  }
  if (plan.lessons.length === 0) {
    // All caught up: practising chosen concepts is the way to teach today
    fill(actions, el("a", { class: "button button--large", attrs: { href: "/teach/choose" },
      text: "Choose what to teach" }));
    return;
  }
  const start = el("button", {
    class: "button button--large",
    text: "Start session",
    attrs: { type: "button", "data-busy-text": "Getting your session ready…" },
  });
  start.addEventListener("click", () => void whileBusy(start, startSession));
  fill(actions, start, choose);
}

async function startSession(): Promise<void> {
  pageProblem.hidden = true;
  const result = await post<TeachingSession>("/api/sessions");
  if (!result.ok) {
    showProblem(result.error.message);
    return;
  }
  goTo(`/session/${result.data.id}`);
}
