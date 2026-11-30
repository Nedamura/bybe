// Home page. For now (step 7.1) it only proves the pipeline works: TypeScript, compiled to
// JavaScript, calls the API with the sign-in cookie and shows the reply. Step 7.3 builds Home.

import { get } from "./api.js";
import type { Account } from "./types.js";

const status = document.querySelector<HTMLElement>("[data-account-status]");

async function showAccount(): Promise<void> {
  if (status === null) return;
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

void showAccount();
