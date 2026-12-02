// Jargon Buster's term card (DEC-042 item 4; Figma "Jargon Buster / Term card", "Card cracks",
// and "Term busted"): Lino holds up a card with the word he doesn't understand. When the student
// sends an explanation the card cracks; when Lino gets it, the card splits in two, turns green,
// and little fragments fly out.
//
// Figma draws the two halves as fixed shapes cut for "foreign | key?". Here the words change, so
// the shapes are drawn in code (SVG) with the same outline, shadow, and zig-zag crack, placed
// where the word splits: between its words, or in the middle of a one-word term.

import { el, staticUrl } from "./dom.js";

const SVG = "http://www.w3.org/2000/svg";
const PAD = 20; // space before the first part, as in Figma
const CRACK_GAP = 10; // space between the first part and the crack
const AFTER_CRACK = 36; // space between the crack and the second part
const PAD_END = 24;

export type CardState = "whole" | "cracked" | "busted";

export interface TermCard {
  element: HTMLElement;
  /** Measure the words and draw the shapes again (after the fonts have loaded, for example). */
  layout(): void;
  setState(state: CardState, animate?: boolean): void;
}

function svg(tag: string, attrs: Record<string, string>): SVGElement {
  const element = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attrs)) element.setAttribute(name, value);
  return element;
}

/** The term with a question mark, split in two where the crack goes. */
export function splitTerm(term: string): [string, string] {
  const words = term.trim().split(/\s+/);
  if (words.length > 1) {
    const half = Math.ceil(words.length / 2);
    return [words.slice(0, half).join(" "), `${words.slice(half).join(" ")}?`];
  }
  const middle = Math.ceil(term.length / 2);
  return [term.slice(0, middle), `${term.slice(middle)}?`];
}

/** The rounded card outline from x = 0 to `width` (Figma: radius about 20, 2.5px ink line). */
function wholePath(width: number): string {
  const w = width;
  return `M24 2H${w - 24}C${w - 10} 2 ${w - 3} 9 ${w - 3} 23V87C${w - 3} 101 ${w - 10} 108 ${w - 24} 108H24C10 108 3 101 3 87V23C3 9 10 2 24 2Z`;
}

/** The left half: the card's left side up to the zig-zag crack at `c` (Figma's left card stock). */
function leftPath(c: number): string {
  return `M24 2H${c + 32}L${c + 8} 43L${c + 28} 52L${c} 108H24C10 108 3 101 3 87V23C3 9 10 2 24 2Z`;
}

/** The right half: from the crack at `c` to the card's right side (Figma's right card stock). */
function rightPath(c: number, width: number): string {
  const w = width;
  return `M${c + 32} 2H${w - 24}C${w - 10} 2 ${w - 3} 9 ${w - 3} 23V87C${w - 3} 101 ${w - 10} 108 ${w - 24} 108H${c}L${c + 28} 52L${c + 8} 43Z`;
}

/** A shape with its hard shadow under it (Figma: the same shape, 4px lower, in ink). */
function shape(className: string): { group: SVGElement; shadow: SVGElement; face: SVGElement; text: SVGElement } {
  const group = svg("g", { class: className });
  const shadow = svg("path", { class: "term-card__shadow", transform: "translate(0 4)" });
  const face = svg("path", { class: "term-card__face" });
  const text = svg("text", { class: "term-card__text", y: "56", "dominant-baseline": "central" });
  group.append(shadow, face, text);
  return { group, shadow, face, text };
}

let measurer: CanvasRenderingContext2D | null = null;

function textWidth(text: string, sample: Element): number {
  measurer ??= document.createElement("canvas").getContext("2d");
  const style = getComputedStyle(sample);
  if (!measurer) return text.length * 24;
  measurer.font = style.font || `700 44px serif`;
  return measurer.measureText(text).width;
}

export function termCard(term: string): TermCard {
  const [first, second] = splitTerm(term);
  const drawing = svg("svg", { class: "term-card__svg", height: "117", "aria-hidden": "true" });
  const whole = shape("term-card__whole");
  const left = shape("term-card__half term-card__half--left");
  const right = shape("term-card__half term-card__half--right");
  whole.text.textContent = `${term}?`;
  whole.text.setAttribute("text-anchor", "middle");
  left.text.textContent = first;
  right.text.textContent = second;
  drawing.append(whole.group, left.group, right.group);

  const fragment = (name: string, width: number, height: number) =>
    el("img", {
      class: `term-card__fragment term-card__fragment--${name}`,
      attrs: { src: staticUrl(`jargon/fragment-${name}.svg`), width: String(width), height: String(height), alt: "" },
    });

  const element = el(
    "div",
    { class: "term-card", attrs: { "data-state": "whole" } },
    drawing,
    fragment("top-left", 16, 21),
    fragment("top-right", 24, 22),
    fragment("low", 20, 22),
    fragment("center", 13, 14),
    el("img", { class: "term-card__sparkle", attrs: { src: staticUrl("jargon/sparkle.svg"), width: "25", height: "25", alt: "" } }),
    el("span", { class: "visually-hidden", text: `${term}?` }),
  );

  function layout(): void {
    const firstWidth = textWidth(first, left.text);
    const secondWidth = textWidth(second, right.text);
    const crack = Math.round(PAD + firstWidth + CRACK_GAP);
    const width = Math.round(crack + AFTER_CRACK + secondWidth + PAD_END);
    drawing.setAttribute("width", String(width));
    drawing.setAttribute("viewBox", `0 0 ${width} 117`);
    for (const [part, path] of [
      [whole, wholePath(width)],
      [left, leftPath(crack)],
      [right, rightPath(crack, width)],
    ] as const) {
      part.shadow.setAttribute("d", path);
      part.face.setAttribute("d", path);
    }
    whole.text.setAttribute("x", String(width / 2));
    left.text.setAttribute("x", String(PAD));
    right.text.setAttribute("x", String(crack + AFTER_CRACK));
    element.style.setProperty("--crack-x", `${crack}px`);
  }

  function setState(state: CardState, animate = true): void {
    element.classList.toggle("term-card--still", !animate);
    element.dataset.state = state;
  }

  layout();
  void document.fonts?.ready.then(layout);
  return { element, layout, setState };
}
