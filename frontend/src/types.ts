// The shapes of the API's replies, copied from the Flask routes (DEC-033 item 2).
//
// These are a promise about what the backend sends, not a check: if a route changes, update the
// type here too. Types are added step by step, as each screen needs them.

/** Lino's colours, as `bybe/accounts.py` LINO_COLORS lists them. */
export type LinoColor = "yellow" | "white" | "brown" | "grey" | "blue" | "pink";

/** Lino's growth stages (`bybe/progress/rules.py`). */
export type LinoStage = "egg" | "duckling" | "young_duck" | "adult_duck";

/** The account level (`level_progress` in `bybe/progress/rules.py`). */
export interface LevelProgress {
  level: number;
  xp_into_level: number;
  xp_for_next_level: number;
}

/** `progress_summary` in `bybe/progress/awards.py`. */
export interface Progress {
  total_xp: number;
  level: LevelProgress;
  lino_stage: LinoStage;
  streak: { days: number; best: number };
  /** Mastery Points and the rank (`bybe/progress/mastery.py`). Typed when a screen shows it. */
  mastery: unknown;
  /** Titles per subject area (`bybe/progress/titles.py`). Typed when a screen shows it. */
  titles: unknown;
}

/** GET /api/me, and the sign-up and sign-in replies (`account` in `bybe/routes/auth.py`). */
export interface Account {
  id: number;
  username: string;
  lino: { name: string; color: LinoColor };
  /** ISO 8601 date and time in UTC, for example "2026-11-28T08:15:00Z". */
  created_at: string;
  progress: Progress;
}
