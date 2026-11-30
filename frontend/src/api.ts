// Talking to Bybe's JSON API (DEC-033 item 2).
//
// Every page calls the backend through request() (or the get/post/patch/del shortcuts), so the
// rules live in one place:
// - bodies are always sent as JSON (the backend refuses other writes with 415 JSON_REQUIRED),
//   except file uploads, which are sent as FormData;
// - the sign-in cookie goes with every request;
// - every reply comes back as an ApiResult, so the caller must check `ok` before using `data`.

/** A problem the backend reported, or a network failure (status 0). */
export interface ApiError {
  status: number;
  /** For example "NOT_SIGNED_IN" or "SESSION_FULL". Missing when the backend didn't send one. */
  code: string | null;
  /** A sentence that can be shown to the student as is. */
  message: string;
  /** Problems with single form fields, for example { username: "That username is taken." }. */
  fields: Record<string, string>;
}

/**
 * The result of a request. TypeScript only lets you read `data` after checking `ok`:
 *
 *     const result = await get<Account>("/api/me");
 *     if (!result.ok) { show(result.error.message); return; }
 *     result.data.username;   // allowed here, because ok is true
 */
export type ApiResult<T> =
  | { ok: true; status: number; data: T }
  | { ok: false; status: number; error: ApiError };

type Method = "GET" | "POST" | "PATCH" | "DELETE";

const OFFLINE_MESSAGE = "Can't reach Bybe right now. Check your connection and try again.";
const UNKNOWN_MESSAGE = "Something went wrong. Please try again.";

export async function request<T>(
  method: Method,
  path: string,
  body?: unknown,
): Promise<ApiResult<T>> {
  const init: RequestInit = { method, credentials: "same-origin", headers: {} };
  if (body instanceof FormData) {
    init.body = body; // the browser sets the multipart content type itself
  } else if (body !== undefined) {
    init.body = JSON.stringify(body);
    init.headers = { "Content-Type": "application/json" };
  }

  let response: Response;
  try {
    response = await fetch(path, init);
  } catch {
    return { ok: false, status: 0, error: problem(0, null, OFFLINE_MESSAGE) };
  }

  const reply = await readJson(response);
  if (response.ok) {
    return { ok: true, status: response.status, data: reply as T };
  }
  return { ok: false, status: response.status, error: toApiError(response.status, reply) };
}

export const get = <T>(path: string) => request<T>("GET", path);
export const post = <T>(path: string, body?: unknown) => request<T>("POST", path, body);
export const patch = <T>(path: string, body?: unknown) => request<T>("PATCH", path, body);
export const del = <T>(path: string) => request<T>("DELETE", path);

/** The reply's JSON, or null when it has none (or isn't JSON). */
async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch {
    return null;
  }
}

/**
 * The backend sends errors in two shapes:
 *   {"error_code": "...", "error": "..."}            a problem with the whole request
 *   {"errors": {"field": "message", ...}}            problems with form fields
 */
function toApiError(status: number, reply: unknown): ApiError {
  if (!isObject(reply)) {
    return problem(status, null, UNKNOWN_MESSAGE);
  }
  const fields: Record<string, string> = {};
  if (isObject(reply.errors)) {
    for (const [field, message] of Object.entries(reply.errors)) {
      if (typeof message === "string") fields[field] = message;
    }
  }
  const code = typeof reply.error_code === "string" ? reply.error_code : null;
  const firstField = Object.values(fields)[0];
  const message =
    typeof reply.error === "string" ? reply.error : (firstField ?? UNKNOWN_MESSAGE);
  return { status, code, message, fields };
}

function problem(status: number, code: string | null, message: string): ApiError {
  return { status, code, message, fields: {} };
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
