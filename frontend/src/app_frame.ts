// The app frame shared by every signed-in page (templates/app_base.html): fills in the sidebar's
// Active Pool and makes Sign out work. Each page's script calls startAppFrame() once.

import { get, post } from "./api.js";
import { el, fill, staticUrl } from "./dom.js";
import { required } from "./forms.js";
import { goTo } from "./navigation.js";
import type { PoolModule, PoolSummary, StatusCounts } from "./types.js";

export function startAppFrame(): void {
  void showPool();
  const signOut = required<HTMLButtonElement>("[data-sign-out]");
  signOut.addEventListener("click", () => void signOutNow(signOut));
}

async function showPool(): Promise<void> {
  const list = required<HTMLUListElement>("[data-pool-list]");
  const count = required<HTMLElement>("[data-pool-count]");
  const result = await get<PoolSummary>("/api/pool");
  if (!result.ok) {
    fill(list, el("li", { class: "pool-list__problem", text: result.error.message }));
    return;
  }
  const { modules, max_modules } = result.data;
  count.textContent = `${modules.length} / ${max_modules}`;

  const items: HTMLLIElement[] = modules.map((module) => el("li", {}, poolItem(module)));
  const freeSlots = max_modules - modules.length;
  for (let slot = 0; slot < freeSlots; slot += 1) {
    // The first free place links to the Library; the others are just shown as empty.
    items.push(el("li", {}, slot === 0 ? addModuleSlot() : emptySlot()));
  }
  fill(list, ...items);
}

function poolItem(module: PoolModule): HTMLAnchorElement {
  return el(
    "a",
    { class: "pool-item", attrs: { href: `/library/${module.id}` } },
    el("img", { attrs: { src: staticUrl("icons/folder.svg"), width: "16", height: "16", alt: "" } }),
    el(
      "span",
      { class: "pool-item__text" },
      el("span", { class: "pool-item__title", text: module.title }),
      el("span", { class: "pool-item__counts", text: countsText(module.counts) }),
    ),
  );
}

/** "1 to fix · 3 due · 5 new", leaving out the zeros (screen brief 2). */
export function countsText(counts: StatusCounts): string {
  const parts: string[] = [];
  if (counts.needs_fixing > 0) parts.push(`${counts.needs_fixing} to fix`);
  if (counts.due > 0) parts.push(`${counts.due} due`);
  if (counts.new > 0) parts.push(`${counts.new} new`);
  return parts.length > 0 ? parts.join(" · ") : "Nothing due today";
}

function addModuleSlot(): HTMLAnchorElement {
  return el(
    "a",
    { class: "pool-slot pool-slot--add", attrs: { href: "/library" } },
    el("span", { class: "pool-slot__plus", text: "+", attrs: { "aria-hidden": "true" } }),
    "Add a module",
  );
}

function emptySlot(): HTMLSpanElement {
  return el(
    "span",
    { class: "pool-slot" },
    el("span", { class: "pool-slot__plus", text: "+", attrs: { "aria-hidden": "true" } }),
    "Empty slot",
  );
}

async function signOutNow(button: HTMLButtonElement): Promise<void> {
  button.disabled = true;
  const result = await post<{ signed_in: false }>("/api/auth/logout");
  if (!result.ok) {
    button.disabled = false;
    button.textContent = "Couldn't sign out. Try again";
    return;
  }
  goTo("/login");
}
