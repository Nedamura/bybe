// Pop-up windows. They are native <dialog> elements opened with showModal(), so the browser
// keeps keyboard focus inside them and closes them with Esc.

import { el, fill } from "./dom.js";
import { studySheet } from "./reading.js";
import type { ReadingBlock } from "./types.js";

/** Make a dialog's × button (data-dialog-close) and a click outside it close the dialog. */
export function setUpDialog(dialog: HTMLDialogElement): void {
  for (const button of dialog.querySelectorAll<HTMLButtonElement>("[data-dialog-close]")) {
    button.addEventListener("click", () => dialog.close());
  }
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close(); // the backdrop, outside the dialog's box
  });
}

/** Fill a concept dialog (title, key terms, and the concept's notes) and open it. The notes are
 * shown as a study sheet when they have a reading version (DEC-041), otherwise as plain text. */
export function showConcept(
  dialog: HTMLDialogElement,
  concept: { title: string; content: string; key_terms: string[]; reading?: ReadingBlock[] | null },
): void {
  const title = dialog.querySelector<HTMLElement>("[data-concept-dialog-title]");
  const terms = dialog.querySelector<HTMLElement>("[data-concept-dialog-terms]");
  const text = dialog.querySelector<HTMLElement>("[data-concept-dialog-text]");
  if (title) title.textContent = concept.title;
  if (terms) {
    fill(terms, ...concept.key_terms.map((term) => el("span", { class: "chip", text: term })));
    terms.hidden = concept.key_terms.length === 0;
  }
  if (text) {
    const reading = concept.reading ?? [];
    text.classList.toggle("concept-text--sheet", reading.length > 0);
    if (reading.length > 0) fill(text, ...studySheet(reading, concept.key_terms));
    else text.textContent = concept.content;
    text.scrollTop = 0;
  }
  dialog.showModal();
}
