// Import a module (step 7.4, screen brief 3a): upload a PDF or paste text, let Lino check it
// (POST /api/modules/analyze: the CS/IT check and the split into concepts; nothing is saved),
// review the title, subject area, and concepts, then Save to Library (POST /api/modules).

import { post, type ApiError } from "./api.js";
import { startAppFrame } from "./app_frame.js";
import { setUpDialog, showConcept } from "./dialogs.js";
import { el, excerpt, fill } from "./dom.js";
import { required, whileBusy } from "./forms.js";
import { goTo } from "./navigation.js";
import type { ImportPreview, ModuleDetails } from "./types.js";

startAppFrame();
const conceptDialog = required<HTMLDialogElement>("[data-concept-dialog]");
setUpDialog(conceptDialog);

type Stage = "choose" | "checking" | "problem" | "review";
type Source = "pdf" | "text";

let source: Source = "pdf";
let chosenFile: File | null = null;
let preview: ImportPreview | null = null;
let saved = false;

const checkButton = required<HTMLButtonElement>("[data-check]");
const fileInput = required<HTMLInputElement>("[data-file-input]");
const fileName = required<HTMLElement>("[data-file-name]");
const pasteBox = required<HTMLTextAreaElement>("[data-paste]");
const pasteCount = required<HTMLElement>("[data-paste-count]");
const chooseProblem = required<HTMLElement>("[data-choose-problem]");

function showStage(stage: Stage): void {
  for (const section of document.querySelectorAll<HTMLElement>("[data-stage]")) {
    section.hidden = section.dataset.stage !== stage;
  }
  window.scrollTo({ top: 0 });
}

// ------------------------------------------------------------------ 1. choose: PDF or pasted text

const tabs = [...document.querySelectorAll<HTMLButtonElement>("[data-tab]")];
for (const tab of tabs) {
  tab.addEventListener("click", () => chooseSource(tab.dataset.tab === "text" ? "text" : "pdf"));
  // Left and right arrows move between the two tabs, as in other tab lists
  tab.addEventListener("keydown", (event) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    const next = source === "pdf" ? "text" : "pdf";
    chooseSource(next);
    tabs.find((other) => other.dataset.tab === next)?.focus();
  });
}

function chooseSource(chosen: Source): void {
  source = chosen;
  for (const tab of tabs) {
    const active = tab.dataset.tab === chosen;
    tab.classList.toggle("tab--active", active);
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
  }
  for (const panel of document.querySelectorAll<HTMLElement>("[data-panel]")) {
    panel.hidden = panel.dataset.panel !== chosen;
  }
  chooseProblem.hidden = true;
  updateCheckButton();
}

function setFile(file: File | null): void {
  chosenFile = file;
  fileName.textContent = file ? file.name : "No file chosen";
  chooseProblem.hidden = true;
  updateCheckButton();
}

fileInput.addEventListener("change", () => setFile(fileInput.files?.[0] ?? null));

// Dropping a file on the box works like choosing it
const dropZone = required<HTMLElement>("[data-drop-zone]");
dropZone.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropZone.classList.add("drop-zone--over");
});
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("drop-zone--over"));
dropZone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropZone.classList.remove("drop-zone--over");
  setFile(event.dataTransfer?.files[0] ?? null);
});

pasteBox.addEventListener("input", () => {
  const words = countWords(pasteBox.value);
  pasteCount.textContent = `${words.toLocaleString("en")} ${words === 1 ? "word" : "words"}`;
  updateCheckButton();
});

function countWords(text: string): number {
  const trimmed = text.trim();
  return trimmed === "" ? 0 : trimmed.split(/\s+/).length;
}

function updateCheckButton(): void {
  checkButton.disabled = source === "pdf" ? chosenFile === null : pasteBox.value.trim() === "";
}

checkButton.addEventListener("click", () => void checkNotes());

// ------------------------------------------------------------------ 2. checking

async function checkNotes(): Promise<void> {
  let body: FormData | { text: string };
  if (source === "pdf") {
    if (chosenFile === null) return;
    body = new FormData();
    body.append("file", chosenFile);
  } else {
    body = { text: pasteBox.value };
  }

  showStage("checking");
  const result = await post<ImportPreview>("/api/modules/analyze", body);
  if (!result.ok) {
    showImportProblem(result.error);
    return;
  }
  preview = result.data;
  showReview(result.data);
}

// ------------------------------------------------------------------ 3. problem

/** Titles for the problems that get their own screen (screen brief 3a). */
const PROBLEM_TITLES: Record<string, string> = {
  IMAGE_ONLY_PDF: "Lino can't read this PDF",
  OFF_TOPIC: "This isn't about computer science or IT",
  NOT_A_PDF: "This file isn't a PDF",
  ENCRYPTED_PDF: "This PDF is locked",
  CORRUPTED_PDF: "This PDF can't be opened",
  FILE_TOO_LARGE: "This file is too large",
  TOO_MANY_PAGES: "This PDF has too many pages",
  TOO_FEW_WORDS: "These notes are too short",
  TOO_MANY_WORDS: "These notes are too long",
};

function showImportProblem(error: ApiError): void {
  required<HTMLElement>("[data-problem-title]").textContent =
    (error.code && PROBLEM_TITLES[error.code]) || "Lino couldn't use these notes";
  required<HTMLElement>("[data-problem-text]").textContent = error.message;
  // A scanned PDF's text can't be read, but the student can often copy and paste it
  required<HTMLElement>("[data-paste-instead]").hidden =
    !(error.code === "IMAGE_ONLY_PDF" && source === "pdf");
  showStage("problem");
}

required<HTMLButtonElement>("[data-try-again]").addEventListener("click", () => showStage("choose"));
required<HTMLButtonElement>("[data-paste-instead]").addEventListener("click", () => {
  chooseSource("text");
  showStage("choose");
  pasteBox.focus();
});

// ------------------------------------------------------------------ 4. review and save

const titleInput = required<HTMLInputElement>("[data-review-title]");
const areaSelect = required<HTMLSelectElement>("[data-review-area]");
const saveProblem = required<HTMLElement>("[data-save-problem]");

function showReview(found: ImportPreview): void {
  titleInput.value = found.suggested_title || "My notes";
  areaSelect.value = found.subject_area;
  required<HTMLElement>("[data-offline-note]").hidden = !found.offline_mode;
  required<HTMLElement>("[data-review-count]").textContent =
    `${found.concepts.length} ${found.concepts.length === 1 ? "concept" : "concepts"}`;

  fill(
    required<HTMLUListElement>("[data-review-list]"),
    ...found.concepts.map((concept) => {
      const read = el("button", {
        class: "icon-button",
        text: "→",
        attrs: { type: "button", "aria-label": `Read ${concept.title}` },
      });
      read.addEventListener("click", () => showConcept(conceptDialog, concept));
      return el(
        "li",
        { class: "review-card" },
        el(
          "div",
          { class: "review-card__text" },
          el("span", { class: "review-card__title", text: concept.title }),
          el("span", { class: "concept-row__excerpt", text: excerpt(concept.content, 140) }),
          concept.key_terms.length > 0
            ? el("span", { class: "key-terms" },
                ...concept.key_terms.map((term) => el("span", { class: "chip", text: term })))
            : null,
        ),
        read,
      );
    }),
  );

  const skipped = required<HTMLDetailsElement>("[data-skipped]");
  skipped.hidden = found.skipped.length === 0;
  required<HTMLElement>("[data-skipped-count]").textContent = `(${found.skipped.length})`;
  fill(
    required<HTMLElement>("[data-skipped-list]"),
    ...found.skipped.map((part) => el("p", { class: "skipped__part", text: excerpt(part.content, 220) })),
  );

  saveProblem.hidden = true;
  showStage("review");
  titleInput.focus();
}

const saveButton = required<HTMLButtonElement>("[data-save]");
saveButton.addEventListener("click", () => void whileBusy(saveButton, save));

async function save(): Promise<void> {
  if (preview === null) return;
  saveProblem.hidden = true;
  const result = await post<ModuleDetails>("/api/modules", {
    title: titleInput.value.trim(),
    content: preview.text,
    subject_area: areaSelect.value,
    concepts: preview.concepts.map(({ title, content, key_terms }) => ({ title, content, key_terms })),
  });
  if (!result.ok) {
    saveProblem.textContent = result.error.message;
    saveProblem.hidden = false;
    return;
  }
  saved = true;
  goTo(`/library/${result.data.id}?saved=1`);
}

required<HTMLButtonElement>("[data-start-over]").addEventListener("click", () => {
  preview = null;
  showStage("choose");
});

// Leaving the page during review would lose the checked notes, so the browser asks first
window.addEventListener("beforeunload", (event) => {
  if (preview !== null && !saved) event.preventDefault();
});
