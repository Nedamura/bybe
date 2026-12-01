// Sign up page (step 7.2): create the account, which also signs the student in, then open Home.
// Lino's name and colour keep their defaults here; "Name the egg" lets the student choose them
// (step 7.10).

import "./account_switch.js"; // the animated switch to Log in
import { post } from "./api.js";
import { clearProblems, fieldValue, required, showProblems, whileBusy } from "./forms.js";
import { goTo } from "./navigation.js";
import type { Account } from "./types.js";

const form = required<HTMLFormElement>("[data-account-form]");
const submit = required<HTMLButtonElement>('button[type="submit"]', form);

form.addEventListener("submit", (event) => {
  event.preventDefault();
  void whileBusy(submit, signUp);
});

async function signUp(): Promise<void> {
  clearProblems(form);
  // The backend checks the username and password and explains any problem, so the page doesn't
  // repeat its rules (they would drift apart).
  const result = await post<Account>("/api/auth/signup", {
    username: fieldValue(form, "username").trim(),
    password: fieldValue(form, "password"),
  });
  if (!result.ok) {
    showProblems(form, result.error);
    return;
  }
  goTo("/");
}
