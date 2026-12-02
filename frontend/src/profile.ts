// Profile (step 7.9, screen brief 8): the page itself comes from Flask; this runs its two
// dialogs. Edit Profile changes Lino's name (PATCH /api/me), then reloads so
// the page and the sidebar show the change. See all titles lists every title.

import { patch } from "./api.js";
import { startAppFrame } from "./app_frame.js";
import { setUpDialog } from "./dialogs.js";
import { clearProblems, fieldValue, required, showProblems, whileBusy } from "./forms.js";
import type { Account } from "./types.js";

startAppFrame();

// ------------------------------------------------------------------ Edit Profile

const editDialog = required<HTMLDialogElement>("[data-profile-dialog]");
const form = required<HTMLFormElement>("[data-account-form]", editDialog);
const nameInput = required<HTMLInputElement>('input[name="lino_name"]', form);
const nameCount = required<HTMLElement>("[data-name-count]", form);
const saveButton = required<HTMLButtonElement>('button[type="submit"]', form);
setUpDialog(editDialog);

required<HTMLButtonElement>("[data-edit-profile]").addEventListener("click", () => {
  clearProblems(form);
  showChoices();
  editDialog.showModal();
  nameInput.focus();
});

/** "4 / 10 characters", kept up to date as the student types. */
function showChoices(): void {
  const counted = `${nameInput.value.length} / ${nameInput.maxLength} characters`;
  nameCount.dataset.help = counted;
  if (!nameCount.closest(".field--error")) {
    nameCount.textContent = counted;
    nameCount.hidden = false;
  }
}

nameInput.addEventListener("input", showChoices);

form.addEventListener("submit", (event) => {
  event.preventDefault();
  void whileBusy(saveButton, save);
});

async function save(): Promise<void> {
  clearProblems(form);
  const result = await patch<Account>("/api/me", {
    lino_name: fieldValue(form, "lino_name").trim(),
  });
  if (!result.ok) {
    showProblems(form, result.error);
    return;
  }
  window.location.reload();
}

// ------------------------------------------------------------------ All titles

const titlesDialog = document.querySelector<HTMLDialogElement>("[data-titles-dialog]");
if (titlesDialog) {
  setUpDialog(titlesDialog);
  document
    .querySelector<HTMLButtonElement>("[data-all-titles]")
    ?.addEventListener("click", () => titlesDialog.showModal());
}
