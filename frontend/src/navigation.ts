// Moving between pages.

/**
 * The page to open after signing in, from the address's ?next=... (set when a signed-out
 * visitor opened a page that needs an account). Only a path on Bybe itself is allowed, otherwise
 * Home, so a link can't send a student to another site after they sign in. The same rule as
 * safe_next() in bybe/routes/pages.py.
 */
export function safeNext(search: string): string {
  const next = new URLSearchParams(search).get("next");
  if (
    next === null ||
    !next.startsWith("/") ||
    next.startsWith("//") ||
    next.includes("\\") ||
    /[\u0000-\u001f]/.test(next)
  ) {
    return "/";
  }
  return next;
}

/** Open another page of Bybe. */
export function goTo(path: string): void {
  window.location.assign(path);
}
