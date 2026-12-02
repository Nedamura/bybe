// Building page elements in code.
//
// el() always puts text in with textContent, never as HTML, so a module title such as
// "<script>…" shows as those characters instead of running (no cross-site scripting).

type Child = Node | string | null | undefined | false;

interface Options {
  /** CSS classes, separated by spaces. */
  class?: string;
  /** Plain text for the element (ignored when children are given). */
  text?: string;
  /** Attributes, for example { href: "/library", "aria-label": "…" }. */
  attrs?: Record<string, string>;
}

/** Make an element, for example el("a", { class: "button", attrs: { href: "/" } }, "Home"). */
export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  options: Options = {},
  ...children: Child[]
): HTMLElementTagNameMap[K] {
  const element = document.createElement(tag);
  if (options.class) element.className = options.class;
  for (const [name, value] of Object.entries(options.attrs ?? {})) {
    element.setAttribute(name, value);
  }
  if (options.text !== undefined) element.textContent = options.text;
  for (const child of children) {
    if (child === null || child === undefined || child === false) continue;
    element.append(child); // strings become text, not HTML
  }
  return element;
}

/** Replace everything inside `parent` with `children`. */
export function fill(parent: Element, ...children: Child[]): void {
  parent.replaceChildren(...children.filter((child): child is Node | string => !!child));
}

/** The start of some notes on one line, cut at a word, for lists: "Primary keys identify…". */
export function excerpt(text: string, length = 110): string {
  const flat = text.replace(/\s+/g, " ").trim();
  if (flat.length <= length) return flat;
  const lastSpace = flat.lastIndexOf(" ", length);
  return `${flat.slice(0, lastSpace > 0 ? lastSpace : length).trimEnd()}…`;
}

/** The URL of a file in bybe/static/, for example staticUrl("lino/happy.svg"). */
/** The student's name for their duck (the page carries it on <body>), or "Lino". */
export function lino(): string {
  return document.body.dataset.duckName || "Lino";
}

export function staticUrl(path: string): string {
  return `/static/${path}`;
}

/**
 * A date from the API ("2026-12-06") written for people: "Sunday, 6 December".
 * The API's dates are Manila calendar days, so they are read as plain days (no time zone shift).
 */
export function formatDay(isoDate: string): string {
  return new Date(`${isoDate}T00:00:00Z`).toLocaleDateString("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "long",
    timeZone: "UTC",
  });
}
