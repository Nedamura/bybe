// Choose what to teach, step 1 (step 7.5, screen brief 4): pick one module from the Active Pool.
// Each shows how many ticked concepts it has, and how many need fixing, are due, are new, and
// can be practised.

import { get } from "./api.js";
import { el, fill } from "./dom.js";
import { required } from "./forms.js";
import type { PoolModule, PoolSummary } from "./types.js";

const list = required<HTMLUListElement>("[data-module-choices]");
void showModules();

async function showModules(): Promise<void> {
  const result = await get<PoolSummary>("/api/pool");
  if (!result.ok) {
    const problem = required<HTMLElement>("[data-page-problem]");
    problem.textContent = result.error.message;
    problem.hidden = false;
    fill(list);
    return;
  }
  const modules = result.data.modules;
  if (modules.length === 0) {
    fill(
      list,
      el(
        "li",
        { class: "empty-state" },
        el("h2", { class: "empty-state__title", text: "Your Active Pool is empty" }),
        el("p", { text: "Add a module to your Active Pool from your Library, then choose its concepts here." }),
        el("a", { class: "button", attrs: { href: "/library" }, text: "Open Library" }),
      ),
    );
    return;
  }
  fill(list, ...modules.map((module, index) => choice(module, index + 1)));
}

/** "4 available · 1 to fix · 1 due · 1 new · 1 for practice", leaving out the zeros. */
export function availableText(module: PoolModule): string {
  const { needs_fixing, due, new: fresh } = module.counts;
  const practice = Math.max(0, module.included_count - needs_fixing - due - fresh);
  const parts = [`${module.included_count} available`];
  if (needs_fixing > 0) parts.push(`${needs_fixing} to fix`);
  if (due > 0) parts.push(`${due} due`);
  if (fresh > 0) parts.push(`${fresh} new`);
  if (practice > 0) parts.push(`${practice} for practice`);
  return parts.join(" · ");
}

function choice(module: PoolModule, position: number): HTMLLIElement {
  const content = [
    el("span", { class: "choice__number", text: String(position).padStart(2, "0"), attrs: { "aria-hidden": "true" } }),
    el(
      "span",
      { class: "choice__text" },
      el("span", { class: "choice__title", text: module.title }),
      el("span", {
        class: "choice__counts",
        text: module.included_count > 0 ? availableText(module) : "No ticked concepts: tick some in the Library",
      }),
    ),
    el("span", { class: "choice__arrow", text: "→", attrs: { "aria-hidden": "true" } }),
  ];
  if (module.included_count === 0) {
    return el("li", {}, el("span", { class: "choice choice--off" }, ...content));
  }
  return el("li", {}, el("a", { class: "choice", attrs: { href: `/teach/choose/${module.id}` } }, ...content));
}
