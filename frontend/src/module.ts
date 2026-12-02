// Module details (step 7.4, screen brief 3b): the module's concepts in order, each with a tick
// box. Ticks only change while the module is out of the Active Pool; in the pool they are locked
// (DEC-029), and each ticked concept shows its status and Mastery Points instead.

import { get, patch, post } from "./api.js";
import { startAppFrame } from "./app_frame.js";
import { setUpDialog, showConcept } from "./dialogs.js";
import { el, excerpt, fill } from "./dom.js";
import { required } from "./forms.js";
import { setUpPoolDialog } from "./pool_dialog.js";
import { areaSlug } from "./subject_areas.js";
import type {
  Concept,
  ConceptStatus,
  ModuleDetails,
  PoolConcept,
  PoolConcepts,
  PoolSummary,
} from "./types.js";

startAppFrame();
const poolDialog = setUpPoolDialog();
const conceptDialog = required<HTMLDialogElement>("[data-concept-dialog]");
setUpDialog(conceptDialog);

const root = required<HTMLElement>("[data-module]");
const moduleId = Number(root.dataset.moduleId);
const list = required<HTMLUListElement>("[data-concept-list]", root);
const pageProblem = required<HTMLElement>("[data-page-problem]", root);
const areaSelect = required<HTMLSelectElement>("[data-subject-area]", root);

const STATUS_TAG: Record<ConceptStatus, { text: string; tag: string }> = {
  needs_fixing: { text: "Needs fixing", tag: "tag--fix" },
  due: { text: "Due", tag: "tag--due" },
  new: { text: "New", tag: "tag--new" },
  practice: { text: "Practice", tag: "tag--practice" },
};

void showModule();

async function showModule(): Promise<void> {
  const result = await get<ModuleDetails>(`/api/modules/${moduleId}`);
  if (!result.ok) return showProblem(result.error.message);
  const module = result.data;

  // While in the pool, the pool's list says where each ticked concept is in Lino's schedule
  const progress = new Map<number, PoolConcept>();
  if (module.in_pool) {
    const pool = await get<PoolConcepts>(`/api/pool/${moduleId}/concepts`);
    if (pool.ok) {
      for (const concept of pool.data.concepts) progress.set(concept.concept_id, concept);
    }
  }

  showPoolState(module);
  required<HTMLElement>("[data-lock-note]", root).hidden = !module.in_pool;
  areaSelect.addEventListener("change", () => void changeArea(module));
  fill(list, ...module.concepts.map((concept) => conceptRow(concept, module.in_pool, progress.get(concept.id))));
  // The Status and Mastery headings only make sense when the rows show them (in Studying Now)
  required<HTMLElement>("[data-concept-columns]").hidden = progress.size === 0;
  showCounts(module.concepts);
}

function showProblem(message: string): void {
  pageProblem.textContent = message;
  pageProblem.hidden = false;
}

function showCounts(concepts: Concept[]): void {
  const ticked = concepts.filter((concept) => concept.included).length;
  required<HTMLElement>("[data-concept-count]", root).textContent =
    `${concepts.length} ${concepts.length === 1 ? "concept" : "concepts"}`;
  required<HTMLElement>("[data-ticked-count]", root).textContent =
    `${ticked} of ${concepts.length} ticked`;
}

// ------------------------------------------------------------------ the pool

function showPoolState(module: ModuleDetails): void {
  const place = required<HTMLElement>("[data-pool-state]", root);
  if (module.in_pool) {
    const manage = el("button", {
      class: "button button--secondary button--small",
      text: "Remove from Studying Now",
      attrs: { type: "button" },
    });
    manage.addEventListener("click", () => void poolDialog.open());
    fill(place, el("span", { class: "in-pool", text: "✓ Studying now" }), manage);
    return;
  }
  const add = el("button", {
    class: "button button--small",
    text: "+ Add to Studying Now",
    attrs: { type: "button" },
  });
  add.addEventListener("click", async () => {
    add.disabled = true;
    const result = await post<PoolSummary>("/api/pool", { module_id: moduleId });
    if (!result.ok) {
      add.disabled = false;
      if (result.error.code === "POOL_FULL") await poolDialog.open(result.error.message);
      else showProblem(result.error.message);
      return;
    }
    window.location.assign(`/library/${moduleId}`); // reload without ?saved=1, sidebar included
  });
  fill(place, add);
}

// ------------------------------------------------------------------ concepts

function conceptRow(concept: Concept, inPool: boolean, progress: PoolConcept | undefined): HTMLLIElement {
  const checkbox = el("input", {
    class: "tick",
    attrs: { type: "checkbox", "aria-label": `Study ${concept.title}` },
  });
  checkbox.checked = concept.included;
  checkbox.disabled = inPool; // locked while the module is in the Active Pool
  checkbox.addEventListener("change", () => void tick(concept, checkbox));

  const view = el("button", {
    class: "icon-button",
    text: "→",
    attrs: { type: "button", "aria-label": `Read ${concept.title}` },
  });
  view.addEventListener("click", () => showConcept(conceptDialog, concept));

  const status = progress
    ? el(
        "span",
        { class: "concept-row__progress" },
        el("span", { class: `tag ${STATUS_TAG[progress.status].tag}`, text: STATUS_TAG[progress.status].text }),
        el("span", { class: "concept-row__mp", text: `${progress.mastery_points} MP` }),
      )
    : null;

  return el(
    "li",
    { class: `concept-row${concept.included ? "" : " concept-row--off"}` },
    checkbox,
    el(
      "div",
      { class: "concept-row__text" },
      el("span", { class: "concept-row__title", text: concept.title }),
      el("span", { class: "concept-row__excerpt", text: excerpt(concept.content) }),
    ),
    status,
    view,
  );
}

async function tick(concept: Concept, checkbox: HTMLInputElement): Promise<void> {
  const wanted = checkbox.checked;
  checkbox.disabled = true;
  const result = await patch<Concept>(`/api/modules/${moduleId}/concepts/${concept.id}`, {
    included: wanted,
  });
  checkbox.disabled = false;
  if (!result.ok) {
    checkbox.checked = !wanted; // put it back as it was
    showProblem(result.error.message);
    return;
  }
  concept.included = result.data.included;
  checkbox.closest(".concept-row")?.classList.toggle("concept-row--off", !concept.included);
  const all = [...list.querySelectorAll<HTMLInputElement>(".tick")];
  required<HTMLElement>("[data-ticked-count]", root).textContent =
    `${all.filter((box) => box.checked).length} of ${all.length} ticked`;
}

async function changeArea(module: ModuleDetails): Promise<void> {
  const previous = module.subject_area;
  areaSelect.disabled = true;
  const result = await patch<ModuleDetails>(`/api/modules/${moduleId}`, {
    subject_area: areaSelect.value,
  });
  areaSelect.disabled = false;
  if (!result.ok) {
    areaSelect.value = previous;
    showProblem(result.error.message);
    return;
  }
  module.subject_area = result.data.subject_area;
  // The chip takes the new subject's colour
  areaSelect.closest<HTMLElement>(".area-select")?.setAttribute("data-area", areaSlug(module.subject_area));
}
