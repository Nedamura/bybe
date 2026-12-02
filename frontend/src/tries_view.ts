// Lino Tries It, inside the Teach Lino chat (DEC-042 item 4, DEC-043; Figma "Session · Mind
// Trace"): Lino's first attempt as a table, code, or a flowchart, the student picking his mistake
// (a statement, a line, or a box), a hint after a wrong pick, then "Lino tries again" with the fix
// and "Mistake spotted". session.ts puts these entries in the chat and sends the picks; the server
// checks them. (Figma's "Replay example" was left out at the owner's request, 2026-12-02.)

import { el, lino, staticUrl } from "./dom.js";
import type { LinoTry, TryVersion } from "./types.js";

export interface TryActions {
  bubble: (text: string) => HTMLLIElement;
  /** The student picks a part (its index); null while a pick is on its way. */
  onPick: ((choice: number) => void) | null;
  onSkip: () => void;
  open: boolean;
}

const LETTERS = "ABCD";

/** The entries of a Lino Tries It detour in the chat. */
export function tryEntries(attempt: LinoTry, actions: TryActions): HTMLLIElement[] {
  if (!attempt.fits) {
    return [actions.bubble("Hmm, I can't think of a good way to try this one myself. Let's keep going!")];
  }
  const solved = attempt.solved;
  const entries: HTMLLIElement[] = [actions.bubble(solved ? attempt.fixed_line ?? "" : attempt.opening ?? "")];
  const card = attemptCard(attempt, solved ? "fixed" : "first", actions);
  entries.push(el("li", { class: "chat__try" }, card));

  if (!solved && actions.open) entries.push(...picker(attempt, actions));
  if (!solved && attempt.hint) entries.push(el("li", { class: "try-hint", attrs: { role: "status" }, text: attempt.hint }));
  if (solved) {
    const spotted = el("li", { class: "try-spotted" },
      el("p", { class: "try-spotted__label", text: attempt.spotted ? "Mistake spotted" : `${lino()}'s mistake` }),
      el("p", { class: "try-spotted__text", text: attempt.explanation ?? "" }),
      attempt.student_quote
        ? el("p", { class: "try-spotted__quote", text: `It came from what you said: “${attempt.student_quote}”` })
        : null);
    entries.push(spotted);
  }
  if (!solved && actions.open) {
    const skip = el("button", { class: "composer__skip", text: "Skip this", attrs: { type: "button" } });
    skip.addEventListener("click", () => actions.onSkip());
    entries.push(el("li", { class: "try-skip" }, skip));
  }
  return entries;
}

/** "Lino's first attempt" or "Lino tries again", in the attempt's format. */
function attemptCard(attempt: LinoTry, version: "first" | "fixed", actions: TryActions): HTMLElement {
  const data = (version === "first" ? attempt.first_attempt : attempt.fixed_attempt) ?? {};
  const card = el("div", { class: `try-card try-card--${version}` },
    el("p", { class: "try-card__label", text: version === "first" ? `${lino()}'s first attempt` : `${lino()} tries again` }));
  const picking = version === "first" && !attempt.solved && actions.open && actions.onPick !== null;
  if (attempt.format === "table") card.append(tablesView(data, version));
  else if (attempt.format === "code") card.append(codeView(data, version, attempt, picking ? actions : null));
  else card.append(flowchartView(data, version, attempt, picking ? actions : null));
  if (data.caption) card.append(el("p", { class: "try-card__caption", text: data.caption }));
  return card;
}

// ---------------------------------------------------------------- the formats

function tablesView(data: TryVersion, version: "first" | "fixed"): HTMLElement {
  return el("div", { class: "try-tables" }, ...(data.tables ?? []).map((table) =>
    el("div", { class: "try-table" },
      el("p", { class: "try-table__title", text: table.title }),
      el("table", {},
        el("thead", {}, el("tr", {}, ...table.columns.map((column) => el("th", { text: column })))),
        el("tbody", {}, ...table.rows.map((row, place) =>
          el("tr", { class: place === table.highlight_row ? `try-row--${version}` : "" },
            ...row.map((cell) => el("td", { text: cell }))))))),
  ));
}

function codeView(data: TryVersion, version: "first" | "fixed", attempt: LinoTry, actions: TryActions | null): HTMLElement {
  const lines = data.code_lines ?? [];
  const wrong = new Set(attempt.picks.filter((pick) => pick !== attempt.mistake));
  const code = version === "fixed"
    ? el("pre", { class: "try-code try-code--fixed" }, el("code", { text: lines.join("\n") }))
    : el("ol", { class: "try-code" }, ...lines.map((line, place) => {
      const part = el(actions ? "button" : "span", {
        class: `try-line${wrong.has(place) ? " try-part--wrong" : ""}`,
        attrs: actions ? { type: "button", "data-part": String(place), draggable: "true", "aria-label": `Line ${place + 1}: ${line.trim()}` } : { "data-part": String(place) },
      }, el("span", { class: "try-line__handle", text: "⠿", attrs: { "aria-hidden": "true" } }), el("code", { text: line }));
      if (actions && actions.onPick) {
        const pickIt = actions.onPick;
        part.addEventListener("click", () => pickIt(place));
        part.addEventListener("dragstart", (event) => (event as DragEvent).dataTransfer?.setData("text/plain", String(place)));
      }
      return el("li", {}, part);
    }));
  const outputs = data.outputs ?? [];
  return el("div", { class: "try-code-wrap" },
    el("div", {}, el("p", { class: "try-sub", text: "Code" }), code),
    outputs.length > 0
      ? el("div", {},
        el("p", { class: "try-sub", text: "Result after each step" }),
        el("ul", { class: `try-outputs try-outputs--${version}` }, ...outputs.map((output) =>
          el("li", {}, el("span", { text: output.label }), el("strong", { text: output.value })))))
      : null);
}

function flowchartView(data: TryVersion, version: "first" | "fixed", attempt: LinoTry, actions: TryActions | null): HTMLElement {
  const holder = el("div", { class: `try-flow try-flow--${version}`, attrs: { "aria-busy": "true" } },
    el("p", { class: "try-sub", text: `Drawing ${lino()}'s flowchart…` }));
  // A text list of the boxes too, for screen readers and if the drawing can't load
  const nodes = data.nodes ?? [];
  void drawFlowchart(holder, data.mermaid ?? "", nodes.map((node) => node.id), version, attempt, actions);
  return holder;
}

// ---------------------------------------------------------------- picking

function picker(attempt: LinoTry, actions: TryActions): HTMLLIElement[] {
  const wrong = new Set(attempt.picks.filter((pick) => pick !== attempt.mistake));
  if (attempt.format === "table") {
    return [
      el("li", { class: "try-ask", text: `Select the mistake in ${lino()}'s reasoning.` }),
      el("li", { class: "try-choices" }, el("ol", {}, ...(attempt.statements ?? []).map((statement, place) => {
        const button = el("button", {
          class: `try-choice${wrong.has(place) ? " try-part--wrong" : ""}`,
          attrs: { type: "button", "data-part": String(place) },
        }, el("span", { class: "try-choice__letter", text: LETTERS[place] ?? "" }), el("span", { text: statement }),
        el("span", { class: "try-choice__arrow", text: "→", attrs: { "aria-hidden": "true" } }));
        if (actions.onPick) {
          const pickIt = actions.onPick;
          button.addEventListener("click", () => pickIt(place));
        } else button.disabled = true;
        return el("li", {}, button);
      }))),
    ];
  }
  if (attempt.format === "code") {
    const zone = el("div", { class: "try-drop" },
      el("p", { class: "try-drop__title", text: "Drop the mistaken line here" }),
      el("p", { class: "try-drop__text", text: "You can also select a line." }));
    zone.addEventListener("dragover", (event) => { event.preventDefault(); zone.classList.add("try-drop--over"); });
    zone.addEventListener("dragleave", () => zone.classList.remove("try-drop--over"));
    zone.addEventListener("drop", (event) => {
      event.preventDefault();
      zone.classList.remove("try-drop--over");
      const place = Number(event.dataTransfer?.getData("text/plain"));
      if (Number.isInteger(place) && actions.onPick) actions.onPick(place);
    });
    return [el("li", { class: "try-drop-wrap" }, zone)];
  }
  return [el("li", { class: "try-ask" },
    el("span", { text: "Select the box that contains the mistake." }),
    el("span", { class: "try-ask__sub", text: "Choose the input, the decision, or one of the outcomes." }))];
}

// ---------------------------------------------------------------- Mermaid.js (loaded only when needed)

interface MermaidApi {
  initialize(config: Record<string, unknown>): void;
  render(id: string, text: string): Promise<{ svg: string }>;
}

let mermaidLoading: Promise<MermaidApi> | null = null;

function loadMermaid(): Promise<MermaidApi> {
  mermaidLoading ??= new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = staticUrl("vendor/mermaid/mermaid.min.js");
    script.onload = () => {
      const mermaid = (window as unknown as { mermaid?: MermaidApi }).mermaid;
      if (!mermaid) return reject(new Error("Mermaid didn't load"));
      mermaid.initialize({
        startOnLoad: false,
        securityLevel: "strict",
        theme: "base",
        themeVariables: {
          fontFamily: "Hornbill, DM Sans, sans-serif",
          fontSize: "15px",
          lineColor: "#252525",
          primaryColor: "#f3eedc",
          primaryBorderColor: "#252525",
          edgeLabelBackground: "#fffdf8",
        },
        flowchart: { htmlLabels: false, curve: "linear" },
      });
      resolve(mermaid);
    };
    script.onerror = () => reject(new Error("Mermaid didn't load"));
    document.head.append(script);
  });
  return mermaidLoading;
}

let drawings = 0; // the boxes are coloured by bybe.css (.try-flow .node), by their kind

async function drawFlowchart(holder: HTMLElement, text: string, ids: string[], version: "first" | "fixed",
  attempt: LinoTry, actions: TryActions | null): Promise<void> {
  try {
    const mermaid = await loadMermaid();
    // Mermaid sizes each box by measuring its text: measure with the page's fonts, not a fallback
    await document.fonts?.ready;
    drawings += 1;
    const { svg } = await mermaid.render(`lino-flow-${drawings}`, text);
    holder.innerHTML = svg; // Mermaid's own output, in strict mode, from text the server built
    holder.removeAttribute("aria-busy");
  } catch {
    holder.replaceChildren(el("p", { class: "try-sub", text: "The flowchart couldn't be drawn. Its boxes:" }));
  }
  const wrong = new Set(attempt.picks.filter((pick) => pick !== attempt.mistake));
  const boxes = [...holder.querySelectorAll<SVGGElement>("g.node")];
  ids.forEach((id, place) => {
    const box = boxes.find((node) => new RegExp(`-${id}-`).test(node.id));
    if (!box) return;
    box.dataset.part = String(place);
    if (version === "first" && wrong.has(place)) box.classList.add("try-part--wrong");
    if (version === "fixed" && place === attempt.mistake) box.classList.add("try-part--fixed");
    if (actions?.onPick) {
      const pickIt = actions.onPick;
      box.setAttribute("tabindex", "0");
      box.setAttribute("role", "button");
      box.classList.add("try-node--pickable");
      box.addEventListener("click", () => pickIt(place));
      box.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          pickIt(place);
        }
      });
    }
  });
  if (boxes.length === 0 && ids.length > 0) {
    // No drawing: the boxes as buttons, so the student can still pick
    holder.append(el("ol", { class: "try-choices" }, ...ids.map((_, place) => {
      const label = attempt.choices?.[place] ?? "";
      const button = el("button", { class: "try-choice", attrs: { type: "button", "data-part": String(place) } }, el("span", { text: label }));
      if (actions?.onPick) {
        const pickIt = actions.onPick;
        button.addEventListener("click", () => pickIt(place));
      }
      return el("li", {}, button);
    })));
  }
}
