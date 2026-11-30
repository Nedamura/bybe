// Home page. For now it shows who is signed in and lets them sign out; step 7.3 builds Home
// itself and moves Sign out into the sidebar.

import { get, post } from "./api.js";
import { required } from "./forms.js";
import { goTo } from "./navigation.js";
import type { Account } from "./types.js";

const status = required<HTMLElement>("[data-account-status]");
const signOut = required<HTMLButtonElement>("[data-sign-out]");

async function showAccount(): Promise<void> {
  const result = await get<Account>("/api/me");
  if (!result.ok) {
    status.textContent = result.error.message;
    return;
  }
  const { username, lino, progress } = result.data;
  status.textContent =
    `Signed in as ${username}. ${lino.name} is at level ${progress.level.level}, ` +
    `with a ${progress.streak.days}-day streak.`;
}

signOut.addEventListener("click", async () => {
  signOut.disabled = true;
  const result = await post<{ signed_in: false }>("/api/auth/logout");
  if (!result.ok) {
    signOut.disabled = false;
    status.textContent = result.error.message;
    return;
  }
  goTo("/login");
});

void showAccount();
