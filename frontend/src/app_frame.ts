// The app frame shared by every signed-in page (templates/app_base.html). The sidebar, with the
// Active Pool, arrives already filled in from Flask (templates/_sidebar.html), so here we only
// make Sign out work. Each page's script calls startAppFrame() once.

import { post } from "./api.js";
import { required } from "./forms.js";
import { goTo } from "./navigation.js";

export function startAppFrame(): void {
  const signOut = required<HTMLButtonElement>("[data-sign-out]");
  signOut.addEventListener("click", () => void signOutNow(signOut));
}

async function signOutNow(button: HTMLButtonElement): Promise<void> {
  button.disabled = true;
  const result = await post<{ signed_in: false }>("/api/auth/logout");
  if (!result.ok) {
    button.disabled = false;
    button.textContent = "Couldn't sign out. Try again";
    return;
  }
  goTo("/login");
}
