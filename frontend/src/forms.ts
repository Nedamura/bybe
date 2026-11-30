// Helpers shared by every form: showing the backend's problems next to the right field, and
// keeping the submit button from being pressed twice while a request is on its way.
//
// The templates mark the pieces with data attributes:
//   <form data-account-form>
//     <p data-form-problem hidden></p>                 a problem with the whole form
//     <div class="field" data-field="username">        one field ...
//       <input name="username">
//       <p data-field-problem data-help="...">         ... with its help text or its problem
//   <button type="submit" data-busy-text="Logging in…">

import type { ApiError } from "./api.js";

/** Find an element the page can't work without, or stop with a clear message for developers. */
export function required<T extends Element>(selector: string, root: ParentNode = document): T {
  const element = root.querySelector<T>(selector);
  if (element === null) {
    throw new Error(`This page is missing ${selector}`);
  }
  return element;
}

/** The text typed into a field. */
export function fieldValue(form: HTMLFormElement, name: string): string {
  const input = form.elements.namedItem(name);
  return input instanceof HTMLInputElement ? input.value : "";
}

/** Show the backend's problems: under each field it names, otherwise above the form. */
export function showProblems(form: HTMLFormElement, error: ApiError): void {
  clearProblems(form);
  const fieldNames = Object.keys(error.fields);
  for (const name of fieldNames) {
    showFieldProblem(form, name, error.fields[name] ?? error.message);
  }
  const shownOnAField = fieldNames.some((name) => form.querySelector(`[data-field="${name}"]`));
  if (!shownOnAField) {
    const problem = required<HTMLElement>("[data-form-problem]", form);
    problem.textContent = error.message;
    problem.hidden = false;
  }
  focusFirstProblem(form);
}

/** Put every field back to its help text (or hide its problem) and hide the form's problem. */
export function clearProblems(form: HTMLFormElement): void {
  required<HTMLElement>("[data-form-problem]", form).hidden = true;
  for (const field of form.querySelectorAll<HTMLElement>("[data-field]")) {
    field.classList.remove("field--error");
    field.querySelector("input")?.removeAttribute("aria-invalid");
    const message = field.querySelector<HTMLElement>("[data-field-problem]");
    if (message === null) continue;
    const help = message.dataset.help;
    message.textContent = help ?? "";
    message.hidden = help === undefined;
  }
}

function showFieldProblem(form: HTMLFormElement, name: string, text: string): void {
  const field = form.querySelector<HTMLElement>(`[data-field="${name}"]`);
  if (field === null) return;
  field.classList.add("field--error");
  field.querySelector("input")?.setAttribute("aria-invalid", "true");
  const message = field.querySelector<HTMLElement>("[data-field-problem]");
  if (message !== null) {
    message.textContent = text;
    message.hidden = false;
  }
}

function focusFirstProblem(form: HTMLFormElement): void {
  const input = form.querySelector<HTMLInputElement>('input[aria-invalid="true"]');
  input?.focus();
}

/** Disable the button and show its busy text while `work` runs, then put it back. */
export async function whileBusy(button: HTMLButtonElement, work: () => Promise<void>) {
  const label = button.textContent;
  button.disabled = true;
  button.textContent = button.dataset.busyText ?? label;
  try {
    await work();
  } finally {
    button.disabled = false;
    button.textContent = label;
  }
}
