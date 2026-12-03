// Choose what to teach, step 2 (step 7.5, screen brief 4): the module's ticked concepts in groups,
// most important first (needs fixing, due, new, practice), each with its Mastery Points. The
// student picks up to the session's limit, then starts: POST /api/sessions {module_id, concept_ids}.
// Since DEC-044 a session is one concept, so the choice is one of them (radio buttons).

import { get, post } from "./api.js";
import { el, fill, lino } from "./dom.js";
import { required, whileBusy } from "./forms.js";
import { goTo } from "./navigation.js";
import type { ConceptStatus, PoolConcept, PoolConcepts, TeachingSession } from "./types.js";

const root = required<HTMLElement>("[data-choose]");
const moduleId = Number(root.dataset.moduleId);
const max = Number(root.dataset.max);
const groupsPlace = required<HTMLElement>("[data-concept-groups]", root);
const selectedCount = required<HTMLElement>("[data-selected-count]", root);
const startButton = required<HTMLButtonElement>("[data-start]", root);
const pageProblem = required<HTMLElement>("[data-page-problem]", root);

const GROUPS: { status: ConceptStatus; title: string; hint: string; tag: string }[] = [
  { status: "needs_fixing", title: "Needs fixing", hint: `${lino()} has a wrong idea about these.`, tag: "tag--fix" },
  { status: "due", title: "Due", hint: "Time to review these.", tag: "tag--due" },
  { status: "new", title: "New", hint: "You haven't taught these yet.", tag: "tag--new" },
  { status: "practice", title: "Practice", hint: "Not due yet. Extra practice is fine.", tag: "tag--practice" },
];

void showConcepts();

async function showConcepts(): Promise<void> {
  const result = await get<PoolConcepts>(`/api/pool/${moduleId}/concepts`);
  if (!result.ok) {
    showProblem(result.error.message);
    fill(groupsPlace);
    return;
  }
  const concepts = result.data.concepts;
  if (concepts.length === 0) {
    fill(groupsPlace, el("p", { class: "notice", text: "This module has no ticked concepts. Tick some in the Library first." }));
    return;
  }
  fill(
    groupsPlace,
    ...GROUPS.map((group) => {
      const members = concepts.filter((concept) => concept.status === group.status);
      if (members.length === 0) return null;
      return el(
        "section",
        { class: "concept-group", attrs: { "aria-label": group.title } },
        el(
          "div",
          { class: "concept-group__head" },
          el("h2", { class: "label", text: group.title }),
          el("span", { class: "concept-group__hint", text: group.hint }),
        ),
        el("ul", { class: "pick-list" }, ...members.map((concept) => pickRow(concept, group.tag, group.title))),
      );
    }),
  );
  updateSelection();
}

function showProblem(message: string): void {
  pageProblem.textContent = message;
  pageProblem.hidden = false;
}

function pickRow(concept: PoolConcept, tag: string, tagText: string): HTMLLIElement {
  const box = el("input", {
    class: "tick",
    attrs: max === 1
      ? { type: "radio", name: "concept", value: String(concept.concept_id) }
      : { type: "checkbox", value: String(concept.concept_id) },
  });
  box.addEventListener("change", updateSelection);
  const overdue =
    concept.days_overdue > 0
      ? el("span", {
          class: "pick__overdue",
          text: `${concept.days_overdue} ${concept.days_overdue === 1 ? "day" : "days"} overdue`,
        })
      : null;
  return el(
    "li",
    {},
    el(
      "label",
      { class: "pick" },
      box,
      el("span", { class: "pick__text" }, el("span", { class: "pick__title", text: concept.title }), overdue),
      el("span", { class: `tag ${tag}`, text: tagText }),
      el("span", { class: "concept-row__mp", text: `${concept.mastery_points} MP` }),
    ),
  );
}

function chosenIds(): number[] {
  return [...groupsPlace.querySelectorAll<HTMLInputElement>(".tick:checked")].map((box) => Number(box.value));
}

/** Show what is chosen, allow starting with 1 or more, and stop at the limit. */
function updateSelection(): void {
  const chosen = chosenIds().length;
  if (max === 1) {
    // One concept per session (DEC-044): picking another one simply switches
    const picked = groupsPlace.querySelector<HTMLInputElement>(".tick:checked");
    const title = picked?.closest(".pick")?.querySelector(".pick__title")?.textContent ?? "";
    selectedCount.textContent = picked ? `Chosen: ${title}` : "None chosen yet";
    startButton.disabled = chosen === 0;
    return;
  }
  selectedCount.textContent = `${chosen} / ${max} selected`;
  startButton.disabled = chosen === 0;
  for (const box of groupsPlace.querySelectorAll<HTMLInputElement>(".tick")) {
    box.disabled = !box.checked && chosen >= max;
    box.closest(".pick")?.classList.toggle("pick--off", box.disabled);
  }
}

startButton.addEventListener("click", () => void whileBusy(startButton, start));

async function start(): Promise<void> {
  pageProblem.hidden = true;
  const result = await post<TeachingSession>("/api/sessions", {
    module_id: moduleId,
    concept_ids: chosenIds(),
  });
  if (!result.ok) {
    showProblem(result.error.message);
    return;
  }
  goTo(`/session/${result.data.id}`);
}
