// Library (step 7.4, screen brief 3): every module with its subject area, how many of its concepts
// are ticked, and whether it is in the Active Pool. Data: GET /api/modules and GET /api/pool.

import { get, patch, post } from "./api.js";
import { startAppFrame } from "./app_frame.js";
import { el, fill, lino, staticUrl } from "./dom.js";
import { required } from "./forms.js";
import { setUpPoolDialog } from "./pool_dialog.js";
import { areaSlug, subjectAreaSelect } from "./subject_areas.js";
import type { ModuleDetails, ModuleList, ModuleSummary, PoolSummary } from "./types.js";

startAppFrame();
const poolDialog = setUpPoolDialog();
const list = required<HTMLUListElement>("[data-module-list]");
const countLabel = required<HTMLElement>("[data-module-count]");
const pageProblem = required<HTMLElement>("[data-page-problem]");

void showLibrary();

async function showLibrary(): Promise<void> {
  const [modules, pool] = await Promise.all([
    get<ModuleList>("/api/modules"),
    get<PoolSummary>("/api/pool"),
  ]);
  if (!modules.ok) return showProblem(modules.error.message);
  if (!pool.ok) return showProblem(pool.error.message);

  const all = modules.data.modules;
  if (all.length === 0) {
    countLabel.textContent = "";
    fill(list, emptyLibrary());
    return;
  }
  const poolFull = pool.data.modules.length >= pool.data.max_modules;
  countLabel.textContent = `${all.length} ${all.length === 1 ? "module" : "modules"}`;
  fill(list, ...all.map((module) => moduleRow(module, poolFull)));
}

function showProblem(message: string): void {
  pageProblem.textContent = message;
  pageProblem.hidden = false;
  fill(list);
}

/** Lino invites the student to import their first notes (screen brief 3, empty state). */
function emptyLibrary(): HTMLLIElement {
  return el(
    "li",
    { class: "empty-state" },
    el("img", { attrs: { src: staticUrl("lino/curious.svg"), width: "119", height: "161", alt: "" } }),
    el("h2", { class: "empty-state__title", text: "No modules yet" }),
    el("p", { text: `Import your notes as a PDF or pasted text, and ${lino()} will help you study them.` }),
    el("a", { class: "button", attrs: { href: "/library/import" }, text: "Import your first notes" }),
  );
}

function moduleRow(module: ModuleSummary, poolFull: boolean): HTMLLIElement {
  const href = `/library/${module.id}`;
  const areaStatus = el("span", { class: "area-status", attrs: { role: "status" } });
  const area = subjectAreaSelect(module.subject_area, `Subject area of ${module.title}`);
  area.addEventListener("change", () => void changeArea(module, area, areaStatus));

  // The row and its subject chip take the subject area's colour (2026-12-02)
  return el(
    "li",
    { class: "module-row", attrs: { "data-area": areaSlug(module.subject_area) } },
    el("span", { class: "module-row__icon" },
      el("img", { attrs: { src: staticUrl("icons/folder.svg"), width: "20", height: "20", alt: "" } })),
    el(
      "div",
      { class: "module-row__main" },
      el("a", { class: "module-row__title", attrs: { href }, text: module.title }),
      el(
        "div",
        { class: "module-row__meta" },
        el("label", { class: "area-select", attrs: { "data-area": areaSlug(module.subject_area) } }, area),
        areaStatus,
        el("span", {
          class: "module-row__counts",
          text: `${module.concept_count} ${module.concept_count === 1 ? "concept" : "concepts"} · ` +
            `${module.included_count} ticked`,
        }),
      ),
    ),
    el(
      "div",
      { class: "module-row__side" },
      poolControl(module, poolFull),
      el("a", { class: "small-link", attrs: { href }, text: "Open module →" }),
    ),
  );
}

/** In the pool, a button to add it, or (when the pool is full) a way to make room. */
function poolControl(module: ModuleSummary, poolFull: boolean): HTMLElement {
  if (module.in_pool) {
    return el("span", { class: "in-pool", text: "✓ Studying now" });
  }
  if (poolFull) {
    const manage = el("button", {
      class: "button button--secondary button--small",
      text: "Manage Studying Now",
      attrs: { type: "button" },
    });
    manage.addEventListener("click", () => void poolDialog.open());
    return el("span", { class: "pool-full" }, el("span", { class: "label", text: "Pool full" }), manage);
  }
  const add = el("button", {
    class: "button button--secondary button--small",
    text: "+ Add to Studying Now",
    attrs: { type: "button" },
  });
  add.addEventListener("click", () => void addToPool(module, add));
  return add;
}

async function addToPool(module: ModuleSummary, button: HTMLButtonElement): Promise<void> {
  button.disabled = true;
  const result = await post<PoolSummary>("/api/pool", { module_id: module.id });
  if (!result.ok) {
    button.disabled = false;
    if (result.error.code === "POOL_FULL") {
      await poolDialog.open(result.error.message);
    } else {
      showProblem(result.error.message);
    }
    return;
  }
  window.location.reload(); // the sidebar's pool comes from Flask, so reload to update it
}

async function changeArea(
  module: ModuleSummary,
  select: HTMLSelectElement,
  status: HTMLElement,
): Promise<void> {
  const previous = module.subject_area;
  select.disabled = true;
  const result = await patch<ModuleDetails>(`/api/modules/${module.id}`, {
    subject_area: select.value,
  });
  select.disabled = false;
  if (!result.ok) {
    select.value = previous;
    status.textContent = result.error.message;
    return;
  }
  module.subject_area = result.data.subject_area;
  for (const coloured of [select.closest(".module-row"), select.closest(".area-select")]) {
    coloured?.setAttribute("data-area", areaSlug(module.subject_area));
  }
  status.textContent = "Saved";
  window.setTimeout(() => (status.textContent = ""), 2500);
}
