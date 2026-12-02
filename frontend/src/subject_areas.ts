// The 12 subject areas (DEC-029). The list comes from the backend (SUBJECT_AREAS in
// bybe/importing/subject_areas.py), which the page puts in <script id="subject-areas">, so it is
// written down in one place only.

import { el } from "./dom.js";
import { required } from "./forms.js";

let areas: string[] | null = null;

export function subjectAreas(): string[] {
  if (areas === null) {
    const data: unknown = JSON.parse(required<HTMLScriptElement>("#subject-areas").textContent ?? "[]");
    areas = Array.isArray(data) ? data.filter((area): area is string => typeof area === "string") : [];
  }
  return areas;
}

/** The subject area as a style name, for its colour: "IT & Society" -> "it-society" (the same
 * as area_slug in bybe/importing/subject_areas.py). */
export function areaSlug(area: string): string {
  return (area || "General Computing").toLowerCase().replace(/[^a-z]+/g, "-").replace(/^-|-$/g, "");
}

/** A <select> of the subject areas with `current` chosen. */
export function subjectAreaSelect(current: string, label: string): HTMLSelectElement {
  return el(
    "select",
    { attrs: { "aria-label": label } },
    ...subjectAreas().map((area) =>
      el("option", { text: area, attrs: area === current ? { value: area, selected: "" } : { value: area } }),
    ),
  );
}
