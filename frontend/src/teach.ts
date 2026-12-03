// Teach (step 7.9c, DEC-037): a card for each Studying Now module, led by the concept its next
// session would teach and the module it belongs to (DEC-044), with the module's progress and one
// main button. Start saves a new session that Lino plans within that module (POST /api/sessions with
// {"module_id"}, no Gemini) and opens it; Continue opens the unfinished session for that module.
// The most urgent module is marked "Next up". Data: GET /api/pool and POST /api/sessions/plan
// (a preview for Lino's line; it saves nothing).

import { get, post } from "./api.js";
import { startAppFrame } from "./app_frame.js";
import { el, fill, lino, staticUrl } from "./dom.js";
import { required, whileBusy } from "./forms.js";
import { lessonTag } from "./lessons.js";
import { areaSlug } from "./subject_areas.js";
import { goTo } from "./navigation.js";
import type { Plan, PlanSituation, PoolModule, PoolSummary, TeachingSession } from "./types.js";

startAppFrame();
const section = required<HTMLElement>("[data-modules]");
const cards = required<HTMLUListElement>("[data-module-cards]");
const pageProblem = required<HTMLElement>("[data-page-problem]");
const openSessionId = Number(section.dataset.openSessionId) || null;
const openModuleId = Number(section.dataset.openModuleId) || null;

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
  const [pool, plan] = await Promise.all([get<PoolSummary>("/api/pool"), post<Plan>("/api/sessions/plan")]);
  if (!pool.ok || !plan.ok) {
    showProblem(!pool.ok ? pool.error.message : !plan.ok ? plan.error.message : "");
    fill(cards);
    return;
  }
  showLino(plan.data);
  showCards(pool.data);
}

function showProblem(message: string): void {
  pageProblem.textContent = message;
  pageProblem.hidden = false;
}

function showLino(plan: Plan): void {
  required<HTMLImageElement>("[data-lino-image]").src = staticUrl(`lino/${MOOD[plan.situation]}.svg`);
  required<HTMLElement>("[data-lino-line]").textContent = plan.lino_line;
}

// ------------------------------------------------------------------ the module cards

function showCards(pool: PoolSummary): void {
  if (pool.modules.length === 0) {
    fill(
      cards,
      el("li", { class: "empty-state" },
        el("h3", { class: "empty-state__title", text: "Nothing in Studying Now yet" }),
        el("p", { text: `Add a module from your Library, and ${lino()} will plan your sessions from it.` }),
        el("a", { class: "button", attrs: { href: "/library" }, text: "Open Library" })),
    );
    return;
  }
  fill(cards, ...pool.modules.map((module) => moduleCard(module, module.id === pool.next_up_module_id)));
  // An unfinished session whose module left Studying Now still gets a way back
  const notice = document.querySelector<HTMLElement>("[data-open-notice]");
  if (notice && !pool.modules.some((module) => module.id === openModuleId)) notice.hidden = false;
}

function moduleCard(module: PoolModule, nextUp: boolean): HTMLLIElement {
  const headingId = `module-${module.id}-title`;
  const next = module.next_lesson ?? null;
  // The concept to teach is the card's title; with nothing due, what the module needs instead
  const title = next ? next.concept_title : module.included_count === 0 ? "No concepts ticked yet" : "All caught up";
  return el(
    "li",
    {
      class: `module-card${nextUp ? " module-card--next" : ""}`,
      attrs: { "aria-labelledby": headingId, "data-area": areaSlug(module.subject_area) },
    },
    el(
      "div",
      { class: "module-card__tags" },
      nextUp ? el("p", { class: "label module-card__next", text: "Next up" }) : null,
      // The subject area, in its colour, so related modules are easy to spot (2026-12-02)
      el("p", { class: "module-card__area", text: module.subject_area }),
    ),
    // The parent module, then the concept and why it is next (DEC-044)
    el("p", { class: "module-card__module", text: module.title }),
    el("h3", { class: "module-card__title", text: title, attrs: { id: headingId } }),
    next ? el("div", { class: "module-card__kind" }, lessonTag(next)) : null,
    progress(module),
    el("p", { class: "module-card__needs", text: needsLine(module) }),
    el("div", { class: "module-card__actions" }, ...actions(module)),
  );
}

/** "4 of 9 introduced", with a bar: how far Lino has got through the module. Retention shows
 * separately, in the needs line (reviews due, needs fixing). */
function progress(module: PoolModule): HTMLElement {
  const { introduced_count: introduced, included_count: included } = module;
  const percent = included > 0 ? Math.round((introduced / included) * 100) : 0;
  return el(
    "div",
    { class: "module-card__progress" },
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
    el("span", { class: "module-card__count", text: `${introduced} of ${included} introduced` }),
  );
}

function needsLine(module: PoolModule): string {
  if (module.included_count === 0) return "No concepts ticked yet.";
  const { needs_fixing: fixing, due, new: fresh } = module.counts;
  const parts = [
    fixing ? `${fixing} ${fixing === 1 ? "needs" : "need"} fixing` : "",
    due ? `${due} ${due === 1 ? "review" : "reviews"} due` : "",
    fresh ? `${fresh} new left` : "",
  ].filter(Boolean);
  return parts.length > 0 ? parts.join(" · ") : "All caught up. You can still practise.";
}

function actions(module: PoolModule): HTMLElement[] {
  const choose = (text: string, main = false) =>
    el("a", { class: main ? "button" : "text-link", attrs: { href: `/teach/choose/${module.id}` }, text });
  if (openSessionId !== null && module.id === openModuleId) {
    return [
      el("a", { class: "button", attrs: { href: `/session/${openSessionId}` }, text: "Continue" }),
      choose("Choose concepts…"),
    ];
  }
  if (module.included_count === 0) {
    return [el("a", { class: "button", attrs: { href: `/library/${module.id}` }, text: "Tick concepts" })];
  }
  const { needs_fixing: fixing, due, new: fresh } = module.counts;
  if (fixing + due + fresh === 0) return [choose("Practise", true)];
  const start = el("button", {
    class: "button",
    text: "Start",
    attrs: { type: "button", "data-busy-text": "Getting your session ready…" },
  });
  start.addEventListener("click", () => void whileBusy(start, () => startSession(module.id)));
  return [start, choose("Choose concepts…")];
}

async function startSession(moduleId: number): Promise<void> {
  pageProblem.hidden = true;
  const result = await post<TeachingSession>("/api/sessions", { module_id: moduleId });
  if (!result.ok) {
    showProblem(result.error.message);
    return;
  }
  goTo(`/session/${result.data.id}`);
}
