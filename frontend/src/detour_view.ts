// The pieces of a detour inside the Teach Lino chat (DEC-043): its markers, Jargon Buster's term
// card with "What Lino understood" (Figma "Session · Jargon Buster"), and Analogy Craft's ticket
// with its matching parts (Figma "Session · Analogy Craft"). session.ts puts them in the chat.

import { el, lino, staticUrl } from "./dom.js";
import { termCard, type CardState, type TermCard } from "./term_card.js";
import type { AnalogyPair } from "./types.js";

/** The marker that opens a detour in the chat: "↳ Detour: Jargon Buster · foreign key". */
export function detourMarker(label: string): HTMLLIElement {
  return el("li", { class: "chat__marker chat__marker--detour" }, el("span", { text: `↳ Detour: ${label}` }));
}

/** The marker that closes a detour: "↩ Back to teaching". */
export function backMarker(): HTMLLIElement {
  return el("li", { class: "chat__marker chat__marker--back" }, el("span", { text: "↩ Back to teaching" }));
}

/** A detour the student skipped ("Skip this"). */
export function skippedNote(): HTMLLIElement {
  return el("li", { class: "chat__skipped", text: "Skipped for now. " + lino() + " will remember it for next time." });
}

/** Lino holding up the term card, in the chat. The card is returned too, to crack or split it. */
export function jargonStage(term: string, state: CardState): { item: HTMLLIElement; card: TermCard } {
  const card = termCard(term);
  card.setState(state, false);
  const item = el("li", { class: "chat__stage" },
    el("img", { class: "chat__stage-lino", attrs: { src: staticUrl(`lino/${state === "busted" ? "happy" : "curious"}.svg`), width: "119", height: "161", alt: "" } }),
    el("div", { class: "chat__stage-card" }, card.element));
  return { item, card };
}

function capitalised(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** The "What Lino understood" card (Figma): Lino, the word, and his one-sentence meaning. */
export function understoodCard(term: string, meaning: string): HTMLLIElement {
  return el("li", { class: "chat__understood" },
    el("div", { class: "understood" },
      el("span", { class: "understood__lino", attrs: { "aria-hidden": "true" } },
        el("img", { attrs: { src: staticUrl("lino/happy.svg"), width: "119", height: "161", alt: "" } })),
      el("div", { class: "understood__text" },
        el("p", { class: "understood__label", text: `What ${lino()} understood` }),
        el("p", { class: "understood__term", text: capitalised(term) }),
        el("p", { class: "understood__meaning", text: meaning }))));
}

/** "Primary keys" -> "primary keys" (an acronym such as "SQL joins" stays as it is). */
export function inSentence(title: string): string {
  return /^[A-Z][a-z]/.test(title) ? title.charAt(0).toLowerCase() + title.slice(1) : title;
}

function pairRow(pair: AnalogyPair): HTMLLIElement {
  return el("li", { class: "ticket__pair" },
    el("span", { text: pair.concept_part }),
    el("img", { class: "ticket__pair-arrows", attrs: { src: staticUrl("analogy/pair-arrows.svg"), width: "17", height: "17", alt: "works like" } }),
    el("span", { text: pair.analogy_part }));
}

/**
 * Analogy Craft's ticket, in the chat: the concept, the analogy (a name field while the student
 * hasn't named it yet), the "works like" stamp, and the matching parts once Lino lined them up.
 */
export function ticketItem(conceptTitle: string, analogy: string | null, pairs: AnalogyPair[]): {
  item: HTMLLIElement;
  nameField: HTMLInputElement | null;
} {
  const icon = (name: string) =>
    el("span", { class: "ticket__icon", attrs: { "aria-hidden": "true" } },
      el("img", { attrs: { src: staticUrl(`analogy/${name}.svg`), width: "18", height: "18", alt: "" } }));
  const nameField = analogy === null
    ? el("input", { class: "ticket__band ticket__name", attrs: { id: "analogy-name", maxlength: "40", autocomplete: "off", placeholder: "Something familiar…" } })
    : null;
  const stock = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  stock.setAttribute("class", "ticket__stock");
  stock.setAttribute("aria-hidden", "true");
  const ticket = el("div", { class: "ticket" },
    stock,
    el("div", { class: "ticket__clippings" },
      el("div", { class: "ticket__clipping" },
        el("p", { class: "ticket__label" }, icon("icon-concept"), "The concept"),
        el("p", { class: "ticket__band", text: conceptTitle })),
      el("div", { class: "ticket__stamp", attrs: { "aria-hidden": "true" } },
        el("img", { class: "ticket__ring", attrs: { src: staticUrl("analogy/stamp-ring.svg"), width: "98", height: "98", alt: "" } }),
        el("img", { class: "ticket__arrows", attrs: { src: staticUrl("analogy/stamp-arrows.svg"), width: "24", height: "24", alt: "" } }),
        el("span", { class: "ticket__works", text: "Works like" })),
      el("div", { class: "ticket__clipping" },
        nameField
          ? el("label", { class: "ticket__label", attrs: { for: "analogy-name" } }, icon("icon-analogy"), "Your analogy")
          : el("p", { class: "ticket__label" }, icon("icon-analogy"), "Your analogy"),
        nameField ?? el("p", { class: "ticket__band", text: analogy ?? "" }))),
    pairs.length > 0
      ? el("div", { class: "ticket__pairs" },
        el("div", { class: "ticket__rule", attrs: { "aria-hidden": "true" } }),
        el("ul", { class: "ticket__pair-list", attrs: { "aria-label": `What ${lino()} matched up` } }, ...pairs.map(pairRow)))
      : null);
  const item = el("li", { class: "chat__ticket" }, ticket);
  new ResizeObserver(() => drawTicket(ticket)).observe(ticket);
  return { item, nameField };
}

// ---- The ticket stock, drawn to the ticket's size (Figma's cut-edge ticket: notched corners,
// scalloped sides, a hard ink shadow, and a red inner outline), so it grows with the matched parts

function ticketPath(x0: number, y0: number, x1: number, y1: number, r: number, bump: number): string {
  const c = (r * 2) / 3;
  const parts = [`M${x0 + r} ${y0}H${x1 - r}`, `C${x1 - r} ${y0 + c} ${x1 - c} ${y0 + r} ${x1} ${y0 + r}`];
  let y = y0 + r + 6.5;
  parts.push(`V${y}`);
  while (y + 10 <= y1 - r) {
    parts.push(`C${x1 - bump} ${y + 2} ${x1 - bump} ${y + 4} ${x1} ${y + 6}V${y + 10}`);
    y += 10;
  }
  parts.push(`V${y1 - r}`, `C${x1 - c} ${y1 - r} ${x1 - r} ${y1 - c} ${x1 - r} ${y1}`, `H${x0 + r}`);
  parts.push(`C${x0 + r} ${y1 - c} ${x0 + c} ${y1 - r} ${x0} ${y1 - r}`);
  y = y1 - r - 6.5;
  parts.push(`V${y}`);
  while (y - 10 >= y0 + r) {
    parts.push(`C${x0 + bump} ${y - 2} ${x0 + bump} ${y - 4} ${x0} ${y - 6}V${y - 10}`);
    y -= 10;
  }
  parts.push(`V${y0 + r}`, `C${x0 + c} ${y0 + r} ${x0 + r} ${y0 + c} ${x0 + r} ${y0}Z`);
  return parts.join("");
}

export function drawTicket(ticket: HTMLElement): void {
  const stock = ticket.querySelector<SVGSVGElement>(".ticket__stock");
  const width = ticket.clientWidth;
  const height = ticket.clientHeight;
  if (!stock || width === 0 || height === 0) return;
  const path = (d: string, className: string) => {
    const element = document.createElementNS("http://www.w3.org/2000/svg", "path");
    element.setAttribute("d", d);
    element.setAttribute("class", className);
    return element;
  };
  stock.setAttribute("viewBox", `0 0 ${width} ${height}`);
  stock.setAttribute("width", String(width));
  stock.setAttribute("height", String(height));
  stock.replaceChildren(
    path(ticketPath(2, 6, width - 2, height - 2, 23, 5.33), "ticket__shadow"),
    path(ticketPath(2, 2, width - 2, height - 6, 23, 5.33), "ticket__face"),
    path(ticketPath(15, 14, width - 15, height - 18, 22, 5.17), "ticket__outline"),
  );
}
