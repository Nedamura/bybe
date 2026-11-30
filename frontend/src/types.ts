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

/** Mastery Points and the rank (`rank_summary` in `bybe/progress/mastery.py`). */
export interface Mastery {
  mastery_points: number;
  rank: { name: string; tier: number; points_needed: number };
  /** null at the top rank. */
  next_rank: { name: string; points_needed: number } | null;
  /** Set while the student is below their rank: it drops one tier on `drops_on` (a date). */
  rank_warning: { points_needed: number; drops_on: string } | null;
}

/** `progress_summary` in `bybe/progress/awards.py`. */
export interface Progress {
  total_xp: number;
  level: LevelProgress;
  lino_stage: LinoStage;
  streak: { days: number; best: number };
  mastery: Mastery;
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

/** How many of a module's ticked concepts need fixing, are due, and are new (`status_counts`). */
export interface StatusCounts {
  needs_fixing: number;
  due: number;
  new: number;
}

/** One module in the Active Pool (`pool_summary` in `bybe/progress/pool.py`). */
export interface PoolModule {
  id: number;
  title: string;
  concept_count: number;
  included_count: number;
  counts: StatusCounts;
}

/** GET /api/pool. */
export interface PoolSummary {
  modules: PoolModule[];
  max_modules: number;
}

/** Why a lesson is in the plan (`bybe/progress/planner.py`). */
export type LessonReason = "review" | "new" | "practice";

/** One planned lesson (`lesson` in `bybe/progress/planner.py`). */
export interface PlannedLesson {
  concept_id: number;
  concept_title: string;
  module_id: number;
  module_title: string;
  reason: LessonReason;
  lesson_type: string;
  lino_line: string;
}

/** The session builder's situations (`bybe/progress/planner.py`). */
export type PlanSituation =
  | "ready"
  | "catching_up"
  | "all_caught_up"
  | "empty_pool"
  | "nothing_ticked"
  | "chosen";

/** POST /api/sessions/plan (`plan_reply` in `bybe/progress/planner.py`). */
export interface Plan {
  lessons: PlannedLesson[];
  situation: PlanSituation;
  lino_line: string;
  overdue_count: number;
  /** The next review day (a date) when all caught up, otherwise null. */
  next_review_on: string | null;
}
