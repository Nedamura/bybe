// Small pieces shared by the pages that show planned lessons.

import { el } from "./dom.js";
import type { PlannedLesson } from "./types.js";

/** The tag on a planned lesson (screen brief 5): Needs fixing, Review, New, or Practice.
 * The same rule as the lesson_tag macro in templates/_lesson_macros.html. */
export function lessonTag(lesson: PlannedLesson): HTMLSpanElement {
  if (lesson.needs_fixing) return el("span", { class: "tag tag--fix", text: "Needs fixing" });
  if (lesson.reason === "review") return el("span", { class: "tag tag--due", text: "Review" });
  if (lesson.reason === "practice") return el("span", { class: "tag tag--practice", text: "Practice" });
  return el("span", { class: "tag tag--new", text: "New" });
}
