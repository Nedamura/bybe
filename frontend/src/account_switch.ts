// Switching between Log in and Sign up (the project owner, 2026-12-01). Clicking "Sign up" or
// "Log in" plays the change on the current page: the form fades out, Lino's art panel slides to
// the other side, and the card's and the panel's colours switch over with a wipe in the same
// direction, like flicking a light switch. Then the other page opens, already in that arrangement,
// and its form fades in. A narrow screen (no panel), reduced motion, or a modified click (a new
// tab) simply follows the link.

const ARRIVED = "bybe.account-switch"; // set just before opening the other page
const EASE = "cubic-bezier(0.7, 0, 0.25, 1)";
const SLIDE_MS = 720;

const card = document.querySelector<HTMLElement>(".account__card");
const panel = document.querySelector<HTMLElement>(".account__panel");
const formSide = document.querySelector<HTMLElement>(".account__form-side");
const link = document.querySelector<HTMLAnchorElement>(".account__switch a");

if (card && panel && formSide && link) {
  arrive(panel, formSide);
  link.addEventListener("click", (event) => {
    const lessMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const modified = event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0;
    if (lessMotion || modified || panel.offsetWidth === 0) return; // the link works as usual
    event.preventDefault();
    void leave(card, panel, formSide, link.href);
  });
}

function panelTexts(panelElement: HTMLElement): HTMLElement[] {
  return [...panelElement.querySelectorAll<HTMLElement>(".account__panel-logo, .account__panel-title, .account__panel-text")];
}

/** Arriving from the other page: the form and the panel's words fade in. */
function arrive(panelElement: HTMLElement, form: HTMLElement): void {
  let arrived = false;
  try {
    arrived = window.sessionStorage.getItem(ARRIVED) === "1";
    window.sessionStorage.removeItem(ARRIVED);
  } catch {
    // storage blocked: the page simply appears
  }
  if (!arrived) return;
  form.animate([{ opacity: 0, transform: "translateY(8px)" }, { opacity: 1, transform: "none" }],
    { duration: 380, easing: "ease-out", fill: "backwards" });
  for (const text of panelTexts(panelElement)) {
    text.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 380, easing: "ease-out", fill: "backwards" });
  }
}

/** Leaving for the other page: fade the form, slide the panel across, and wipe in the other
 * page's colours behind and inside it; then open the other page. */
async function leave(cardElement: HTMLElement, panelElement: HTMLElement, form: HTMLElement, href: string): Promise<void> {
  const cardBox = cardElement.getBoundingClientRect();
  const panelBox = panelElement.getBoundingClientRect();
  const EDGE = 12; // the card's padding (11px) and border (1px)
  const goingLeft = panelBox.left > cardBox.left + cardBox.width / 3; // Log in: the panel is on the right
  const targetLeft = goingLeft ? cardBox.left + EDGE : cardBox.right - EDGE - panelBox.width;

  // The other page's colours, wiping across in the direction the panel travels
  const cardNext = document.createElement("div");
  cardNext.className = "account__card-next";
  const panelNext = document.createElement("div");
  panelNext.className = "account__panel-next";
  cardElement.append(cardNext);
  panelElement.append(panelNext);
  // The card's overlay reaches past the card (by -24px) so its shadow is uncovered too
  const cardFrom = goingLeft ? "inset(-2px 100% -24px -2px)" : "inset(-2px -24px -24px 100%)";
  const panelFrom = goingLeft ? "inset(0 100% 0 0)" : "inset(0 0 0 100%)";
  const timing = { duration: SLIDE_MS, easing: EASE, fill: "forwards" as const };

  form.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 200, easing: "ease-out", fill: "forwards" });
  for (const text of panelTexts(panelElement)) {
    text.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 200, easing: "ease-out", fill: "forwards" });
  }
  cardNext.animate([{ clipPath: cardFrom }, { clipPath: "inset(-2px -24px -24px -2px)" }], timing);
  panelNext.animate([{ clipPath: panelFrom }, { clipPath: "inset(0 0 0 0)" }], timing);
  await panelElement.animate(
    [{ transform: "none" }, { transform: `translateX(${targetLeft - panelBox.left}px)` }], timing,
  ).finished;

  try {
    window.sessionStorage.setItem(ARRIVED, "1");
  } catch {
    // storage blocked: the other page just appears without its fade-in
  }
  window.location.assign(href);
}
