// Switching between Log in and Sign up (the project owner, 2026-12-01 and 2026-12-02). Clicking
// "Sign up" or "Log in" opens the other page at once (the owner: "load the page of the other first
// then do the animation, but dont make it show the other page when it loads make it look like its
// just about to switch"). The other page starts out looking like the page just left: a small
// script in its <head> sets html.account-arriving before anything is drawn, and the stylesheet
// then shows the old page's colours, the art panel on the old page's side, and no form. This
// script plays the switch from there: the panel glides across, the old colours fade away (a fade,
// not a wipe), and the form and the panel's words fade in. A narrow screen (no panel), reduced
// motion, or a modified click (a new tab) simply opens the page as it is.

const ARRIVED = "bybe.account-switch"; // set when leaving; read by the other page's <head> script
const ARRIVING = "account-arriving";
const EASE = "cubic-bezier(0.65, 0, 0.35, 1)"; // a gentle ease-in-out
const SLIDE_MS = 760;
const FADE_IN_MS = 420;

const html = document.documentElement;
const card = document.querySelector<HTMLElement>(".account__card");
const panel = document.querySelector<HTMLElement>(".account__panel");
const formSide = document.querySelector<HTMLElement>(".account__form-side");
const link = document.querySelector<HTMLAnchorElement>(".account__switch a");

try {
  window.sessionStorage.removeItem(ARRIVED); // used once, by this page's <head> script
} catch {
  // storage blocked: no switching animation
}

if (card && panel && formSide) {
  if (html.classList.contains(ARRIVING)) arrive(card, panel, formSide);
  link?.addEventListener("click", (event) => {
    const lessMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const modified = event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0;
    if (lessMotion || modified || panel.offsetWidth === 0) return; // the link works as usual
    try {
      window.sessionStorage.setItem(ARRIVED, "1"); // the other page starts as this one, then switches
    } catch {
      // storage blocked: the other page just appears
    }
    // The link opens the other page now; no animation here
  });
}

function panelTexts(panelElement: HTMLElement): HTMLElement[] {
  return [...panelElement.querySelectorAll<HTMLElement>(".account__panel-logo, .account__panel-title, .account__panel-text")];
}

/** The page opened looking like the page just left: play the switch to this page. Every
 * animation starts from where the stylesheet put things (fill "backwards"), so the "switching"
 * class can go at once without a jump. */
function arrive(cardElement: HTMLElement, panelElement: HTMLElement, form: HTMLElement): void {
  const start = getComputedStyle(panelElement).transform; // the old page's side
  const overlays = cardElement.querySelectorAll<HTMLElement>(".account__card-next, .account__panel-next");

  panelElement.animate([{ transform: start }, { transform: "none" }],
    { duration: SLIDE_MS, easing: EASE, fill: "backwards" });
  for (const overlay of overlays) {
    overlay.animate([{ opacity: 1 }, { opacity: 0 }], { duration: SLIDE_MS, easing: "ease-in-out", fill: "backwards" });
  }
  // The form and the words come in as the panel settles
  const fadeIn = { duration: FADE_IN_MS, delay: SLIDE_MS * 0.55, easing: "ease-out", fill: "backwards" as const };
  form.animate([{ opacity: 0, transform: "translateY(6px)" }, { opacity: 1, transform: "none" }], fadeIn);
  for (const text of panelTexts(panelElement)) text.animate([{ opacity: 0 }, { opacity: 1 }], fadeIn);

  html.classList.remove(ARRIVING);
}
