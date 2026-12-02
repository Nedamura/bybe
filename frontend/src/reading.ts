// A concept's notes as a study sheet (DEC-041), shown in the concept pop-up. The blocks come from
// the server (the reading version: the notes' exact words, arranged) and are built here with
// el(), so the notes' text is always text, never HTML.
//
// The study sheet: a short heading (or a caption repeated on many slides) followed by its text
// becomes a "term | explanation" row, and rows in a row form one sheet; bigger headings start a
// section; paragraphs, lists, and code are shown as they are. Topics are marked in the text.

import { el } from "./dom.js";
import type { ReadingBlock } from "./types.js";

type Child = HTMLElement | string;

/** The notes as elements, ready to put in the pop-up. */
export function studySheet(blocks: ReadingBlock[], topics: string[]): HTMLElement[] {
  const marked = (text: string) => markTopics(text, topics);
  const result: HTMLElement[] = [];
  let sheet: HTMLDListElement | null = null; // the rows being collected

  for (let index = 0; index < blocks.length; index += 1) {
    const block = blocks[index];
    const next = blocks[index + 1];

    // Three or more short headings in a row with no text between them (a diagram's boxes, such
    // as USERS, APPLICATIONS, DBMS): one row of tags
    const run = smallHeadingsFrom(blocks, index);
    if (run.length >= 3) {
      if (sheet) {
        result.push(sheet);
        sheet = null;
      }
      result.push(el("ul", { class: "sheet-tags" }, ...run.map((text) => el("li", { text }))));
      index += run.length - 1;
      continue;
    }

    const isTerm = isSmallHeading(block) || block.type === "label";
    if (isTerm && next && (next.type === "paragraph" || next.type === "list" || next.type === "label")) {
      // A term and the text that explains it (or its caption, such as "Example DBMS"): a row
      sheet ??= el("dl", { class: "sheet" });
      const explanation = next.type === "list" ? [list(next, marked)] : marked(next.text);
      sheet.append(
        el("dt", { class: "sheet__term" }, block.text),
        el("dd", { class: "sheet__text" }, ...explanation),
      );
      index += 1;
      continue;
    }
    if (sheet) {
      result.push(sheet);
      sheet = null;
    }
    result.push(blockElement(block, marked));
  }
  if (sheet) result.push(sheet);
  return result;
}

function isSmallHeading(block: ReadingBlock | undefined): block is { type: "heading"; level: number; text: string } {
  return block?.type === "heading" && block.level === 4;
}

/** The texts of the small headings in a row starting at index (empty if it isn't one). */
function smallHeadingsFrom(blocks: ReadingBlock[], index: number): string[] {
  const texts: string[] = [];
  for (let at = index; isSmallHeading(blocks[at]); at += 1) {
    const block = blocks[at];
    if (isSmallHeading(block)) texts.push(block.text);
  }
  return texts;
}

function blockElement(block: ReadingBlock, marked: (text: string) => Child[]): HTMLElement {
  switch (block.type) {
    case "heading":
      return block.level === 4
        ? el("h4", { class: "sheet-heading sheet-heading--small", text: block.text })
        : el("h3", { class: "sheet-heading", text: block.text });
    case "label":
      return el("p", { class: "sheet-label", text: block.text });
    case "paragraph":
      return el("p", { class: "sheet-paragraph" }, ...marked(block.text));
    case "list":
      return list(block, marked);
    case "code":
      return el("pre", { class: "sheet-code" }, el("code", { text: block.text }));
  }
}

function list(
  block: Extract<ReadingBlock, { type: "list" }>,
  marked: (text: string) => Child[],
): HTMLUListElement {
  return el(
    "ul",
    { class: "sheet-list" },
    ...block.items.map((item) => {
      const numbered = /^\d{1,2}[.)]\s/.test(item.text); // "1. …" keeps its own number
      const classes = ["sheet-list__item"];
      if (item.level === 2) classes.push("sheet-list__item--nested");
      if (numbered) classes.push("sheet-list__item--numbered");
      return el("li", { class: classes.join(" ") }, ...marked(item.text));
    }),
  );
}

/** The text with each topic marked, from the start of a word, in any case ("stack" in
 * "Stacks"); the longest topic wins where two overlap. */
export function markTopics(text: string, topics: string[]): Child[] {
  const words = [...new Set(topics.map((topic) => topic.trim()).filter(Boolean))].sort(
    (a, b) => b.length - a.length,
  );
  if (words.length === 0) return [text];
  const escaped = words.map((word) => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const pattern = new RegExp(`\\b(?:${escaped.join("|")})`, "gi");
  const parts: Child[] = [];
  let last = 0;
  for (const match of text.matchAll(pattern)) {
    const start = match.index ?? 0;
    if (start > last) parts.push(text.slice(last, start));
    parts.push(el("mark", { class: "topic-mark", text: match[0] }));
    last = start + match[0].length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return parts;
}
