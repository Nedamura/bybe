// Log in page (step 7.2): send the username and password, then open the page the student was
// trying to reach (or Home).

import "./account_switch.js"; // the animated switch to Sign up
import { post } from "./api.js";
import { clearProblems, fieldValue, required, showProblems, whileBusy } from "./forms.js";
import { goTo, safeNext } from "./navigation.js";
import type { Account } from "./types.js";

const form = required<HTMLFormElement>("[data-account-form]");
const submit = required<HTMLButtonElement>('button[type="submit"]', form);

form.addEventListener("submit", (event) => {
  event.preventDefault();
  void whileBusy(submit, logIn);
});

async function logIn(): Promise<void> {
  clearProblems(form);
  const username = fieldValue(form, "username").trim();
  const password = fieldValue(form, "password");
  if (username === "" || password === "") {
    showProblems(form, {
      status: 0,
      code: null,
      message: "Enter your username and password.",
      fields: {},
    });
    return;
  }

  const result = await post<Account>("/api/auth/login", { username, password });
  if (!result.ok) {
    showProblems(form, result.error);
    return;
  }
  goTo(safeNext(window.location.search));
}
