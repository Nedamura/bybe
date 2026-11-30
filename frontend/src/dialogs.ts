// Pop-up windows. They are native <dialog> elements opened with showModal(), so the browser
// keeps keyboard focus inside them and closes them with Esc.

import { el, fill } from "./dom.js";

/** Make a dialog's × button (data-dialog-close) and a click outside it close the dialog. */
export function setUpDialog(dialog: HTMLDialogElement): void {
  for (const button of dialog.querySelectorAll<HTMLButtonElement>("[data-dialog-close]")) {
    button.addEventListener("click", () => dialog.close());
  }
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close(); // the backdrop, outside the dialog's box
  });
}

/** Fill a concept dialog (title, key terms, and the concept's notes) and open it. */
export function showConcept(
  dialog: HTMLDialogElement,
  concept: { title: string; content: string; key_terms: string[] },
): void {
  const title = dialog.querySelector<HTMLElement>("[data-concept-dialog-title]");
  const terms = dialog.querySelector<HTMLElement>("[data-concept-dialog-terms]");
  const text = dialog.querySelector<HTMLElement>("[data-concept-dialog-text]");
  if (title) title.textContent = concept.title;
  if (terms) {
    fill(terms, ...concept.key_terms.map((term) => el("span", { class: "chip", text: term })));
    terms.hidden = concept.key_terms.length === 0;
  }
  if (text) text.textContent = concept.content;
  dialog.showModal();
}
