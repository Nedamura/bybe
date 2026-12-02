// "Your Active Pool" (templates/_pool_dialog.html): the modules in the pool, each with a Remove
// button that asks first. Used by the Library and Module details.
//
// After adding or removing a module the page reloads, so the sidebar (filled in by Flask) and
// the page always agree about what is in the pool.

import { del, get } from "./api.js";
import { setUpDialog } from "./dialogs.js";
import { el, fill, lino, staticUrl } from "./dom.js";
import { required } from "./forms.js";
import type { PoolModule, PoolSummary } from "./types.js";

const FULL_INTRO = "All your slots are in use. Remove a module to make room in Studying Now.";
const OPEN_INTRO =
  `The modules you're studying right now. Every session ${lino()} plans comes from these.`;

export interface PoolDialog {
  /** Open the dialog. `message` (for example why a module couldn't be added) is shown on top. */
  open(message?: string): Promise<void>;
}

export function setUpPoolDialog(): PoolDialog {
  const dialog = required<HTMLDialogElement>("[data-pool-dialog]");
  const intro = required<HTMLElement>("[data-pool-dialog-intro]", dialog);
  const problem = required<HTMLElement>("[data-pool-dialog-problem]", dialog);
  const list = required<HTMLUListElement>("[data-pool-dialog-list]", dialog);
  setUpDialog(dialog);

  function showProblem(message: string): void {
    problem.textContent = message;
    problem.hidden = false;
  }

  function row(module: PoolModule, position: number): HTMLLIElement {
    const counts = module.counts;
    const tags = [
      counts.needs_fixing > 0 ? el("span", { class: "tag tag--fix", text: `${counts.needs_fixing} to fix` }) : null,
      counts.due > 0 ? el("span", { class: "tag tag--due", text: `${counts.due} due` }) : null,
      counts.new > 0 ? el("span", { class: "tag tag--new", text: `${counts.new} new` }) : null,
    ];
    const actions = el("div", { class: "pool-manage__actions" });
    const removeButton = el("button", { class: "button button--secondary button--small", text: "Remove", attrs: { type: "button" } });
    actions.append(removeButton);

    // Ask first (screen brief 2): removing pauses the module; Lino keeps what he learned
    removeButton.addEventListener("click", () => {
      const keep = el("button", { class: "button button--secondary", text: "Keep it", attrs: { type: "button" } });
      const confirm = el("button", { class: "button", text: "Remove", attrs: { type: "button" } });
      fill(
        actions,
        el("span", { class: "pool-manage__ask", text: `Remove it? ${lino()} will remember what you taught him.` }),
        keep,
        confirm,
      );
      confirm.focus();
      keep.addEventListener("click", () => {
        fill(actions, removeButton);
        removeButton.focus();
      });
      confirm.addEventListener("click", async () => {
        confirm.disabled = true;
        keep.disabled = true;
        const result = await del<PoolSummary>(`/api/pool/${module.id}`);
        if (!result.ok) {
          showProblem(result.error.message);
          confirm.disabled = false;
          keep.disabled = false;
          return;
        }
        window.location.reload();
      });
    });

    return el(
      "li",
      { class: "pool-manage__item" },
      el("span", { class: "pool-manage__number", text: String(position).padStart(2, "0") }),
      el(
        "div",
        { class: "pool-manage__text" },
        el(
          "a",
          { class: "pool-manage__title", attrs: { href: `/library/${module.id}` } },
          el("img", { attrs: { src: staticUrl("icons/folder.svg"), width: "16", height: "16", alt: "" } }),
          module.title,
        ),
        el("span", { class: "pool-manage__tags" }, ...tags),
        el("span", {
          class: "pool-manage__counts",
          text: `${module.included_count} of ${module.concept_count} concepts ticked`,
        }),
      ),
      actions,
    );
  }

  return {
    async open(message?: string): Promise<void> {
      problem.hidden = true;
      if (message) showProblem(message);
      fill(list, el("li", { class: "module-list__loading", text: "Loading…" }));
      dialog.showModal();

      const result = await get<PoolSummary>("/api/pool");
      if (!result.ok) {
        fill(list);
        showProblem(result.error.message);
        return;
      }
      const { modules, max_modules } = result.data;
      intro.textContent = modules.length >= max_modules ? FULL_INTRO : OPEN_INTRO;
      if (modules.length === 0) {
        fill(list, el("li", { class: "pool-manage__empty", text: "Nothing in Studying Now yet." }));
        return;
      }
      fill(list, ...modules.map((module, index) => row(module, index + 1)));
    },
  };
}
