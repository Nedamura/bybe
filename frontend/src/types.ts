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

/** One concept of a saved module (`Concept.to_dict` in `bybe/models.py`). */
/** One block of a concept's reading version (DEC-041, `bybe/importing/reading.py`). */
export type ReadingBlock =
  | { type: "heading"; level: number; text: string }
  | { type: "label"; text: string }
  | { type: "paragraph"; text: string }
  | { type: "list"; items: { text: string; level: number }[] }
  | { type: "code"; text: string };

export interface Concept {
  id: number;
  position: number;
  title: string;
  /** Exact text from the module's notes (DEC-021). */
  content: string;
  key_terms: string[];
  /** Ticked: studied in the Active Pool. */
  included: boolean;
  /** The same words arranged for reading (DEC-041), or null (shown as plain text). */
  reading?: ReadingBlock[] | null;
}

/** A module as GET /api/modules lists it (`list_modules` in `bybe/routes/modules.py`). */
export interface ModuleSummary {
  id: number;
  title: string;
  description: string | null;
  content: string;
  subject_area: string;
  created_at: string;
  updated_at: string;
  concept_count: number;
  included_count: number;
  in_pool: boolean;
}

/** GET /api/modules. */
export interface ModuleList {
  modules: ModuleSummary[];
}

/** GET /api/modules/<id>, and the reply to saving a module (POST /api/modules). */
export interface ModuleDetails {
  id: number;
  title: string;
  description: string | null;
  content: string;
  subject_area: string;
  created_at: string;
  updated_at: string;
  concepts: Concept[];
  in_pool: boolean;
}

/** A concept's place in Lino's review schedule (`bybe/progress/pool.py`). */
export type ConceptStatus = "needs_fixing" | "due" | "new" | "practice";

/** One ticked concept of a pool module (`concepts_by_status` in `bybe/progress/pool.py`). */
export interface PoolConcept {
  concept_id: number;
  title: string;
  status: ConceptStatus;
  next_review_on: string | null;
  days_overdue: number;
  mastery_points: number;
}

/** GET /api/pool/<module_id>/concepts. */
export interface PoolConcepts {
  module_id: number;
  title: string;
  concepts: PoolConcept[];
}

/** One concept found in imported notes (`analyze` in `bybe/importing/module_importer.py`). */
export interface PreviewConcept {
  position: number;
  title: string;
  content: string;
  key_terms: string[];
  pages: number[];
  /** The same words arranged for reading (DEC-041), or null (shown as plain text). */
  reading?: ReadingBlock[] | null;
}

/** POST /api/modules/analyze: the import preview. Nothing is saved yet. */
export interface ImportPreview {
  source: "pdf" | "text";
  filename: string | null;
  word_count: number;
  /** The whole text of the notes; sent back as `content` when saving. */
  text: string;
  suggested_title: string;
  domain: { checked_by: string; reason: string };
  subject_area: string;
  /** True when Gemini was unavailable and Bybe split the notes on its own (DEC-021). */
  offline_mode: boolean;
  concepts: PreviewConcept[];
  skipped: { content: string; pages: number[] }[];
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
  /** Its subject area (DEC-029), which colours its card (2026-12-02). */
  subject_area: string;
  concept_count: number;
  included_count: number;
  /** Ticked concepts Lino has learned at least once (DEC-037's module progress). */
  introduced_count: number;
  counts: StatusCounts;
  /** The lesson this module's next session would teach (DEC-044: one concept), or null when
   * nothing is due. Only in GET /api/pool. */
  next_lesson?: PlannedLesson | null;
}

/** GET /api/pool. */
export interface PoolSummary {
  modules: PoolModule[];
  max_modules: number;
  /** The most urgent module with something to teach ("Next up", DEC-037), or null. */
  next_up_module_id?: number | null;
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
  /** A review of a wrong idea Lino believes ("Needs fixing"). Missing in plans saved before
   * step 7.5, which counts as false. */
  needs_fixing?: boolean;
  lesson_type: string;
  lino_line: string;
  /** The concept's topics for the topic guide (DEC-035). Missing in plans saved before. */
  key_terms?: string[];
}

/** How far a topic of the topic guide has been taught (DEC-035). */
export type TopicState = "not_yet" | "mentioned" | "explained";

/** One message the student sent while teaching, with Lino's reply (`TeachingAttempt.to_dict`).
 * Several messages about one concept form one Teach Lino conversation (DEC-033 item 4). */
export interface LessonMessage {
  id: number;
  concept_id: number;
  concept_title: string;
  lesson_type: string;
  explanation: string;
  lino_reaction: string;
  /** What Lino still needs; `topics` is the topic guide after this message, and
   * `lino_gets_it` is true when Lino understands the concept (DEC-035 amendment). */
  needs: { topics?: Record<string, TopicState>; lino_gets_it?: boolean } & Record<string, unknown>;
  simplicity: number | null;
  created_at: string;
  /** Only in the reply to POST /api/sessions/<id>/lessons: replies still allowed. */
  messages_left?: number;
  /** Only in that reply too: the detour Lino leads the student into now, or null (DEC-043). */
  detour?: Detour | null;
}

/** A Jargon Buster message's needs (`bybe/lessons/jargon.py`). */
export interface JargonNeeds {
  term: string;
  understood: boolean;
  /** One sentence, shown on the "What Lino understood" card; empty unless understood. */
  what_lino_understood: string;
}

/** A part of the concept and the matching part of the student's analogy. */
export interface AnalogyPair {
  concept_part: string;
  analogy_part: string;
}

/** An Analogy Craft message's needs (`bybe/lessons/analogy.py`). */
export interface AnalogyNeeds {
  /** What the concept is compared with, as the student named it ("Student ID"). */
  analogy: string;
  pairs: AnalogyPair[];
  needs_clarification: boolean;
  done: boolean;
}

/** One table in Lino's attempt; highlight_row is the row showing his decision (-1 for none). */
export interface TryTable {
  title: string;
  columns: string[];
  rows: string[][];
  highlight_row: number;
}

/** A flowchart box in Lino's attempt. */
export interface FlowNode {
  id: string;
  label: string;
  kind: "input" | "process" | "decision" | "outcome";
}

/** One version of Lino's attempt (`bybe/lessons/tries.py`): only its format's fields are there. */
export interface TryVersion {
  tables?: TryTable[];
  caption?: string;
  code_lines?: string[];
  outputs?: { label: string; value: string }[];
  nodes?: FlowNode[];
  edges?: { source: string; target: string; label: string }[];
  /** The flowchart as Mermaid.js text, built by the server from the checked boxes. */
  mermaid?: string;
}

/** Lino Tries It (`try_to_dict` in `bybe/lessons/tries.py`, DEC-042): his attempt with one
 * mistake; the answer comes only once it is spotted (or shown after three wrong picks). */
export interface LinoTry {
  id: number;
  concept_id: number;
  created_at: string;
  fits: boolean;
  skipped: boolean;
  solved: boolean;
  picks: number[];
  /** What Lino said to start the detour. */
  lead: string;
  format?: "table" | "code" | "flowchart";
  opening?: string;
  first_attempt?: TryVersion;
  statements?: string[];
  /** The parts the student can pick: statements, code lines, or flowchart boxes. */
  choices?: string[];
  hint?: string;
  mistake?: number;
  spotted?: boolean;
  fixed_attempt?: TryVersion;
  fixed_line?: string;
  explanation?: string;
  student_quote?: string;
}

/** The detour Lino leads the student into, inside the Teach Lino chat (`detour_for` in
 * `bybe/lessons/detours.py`, DEC-043): chosen by code from his state after every message. */
export interface Detour {
  kind: "jargon" | "analogy" | "tries_it";
  /** Jargon Buster's word; null for the other kinds. */
  term: string | null;
  /** What Lino says to start it ("" when it goes on: his last reply already asks). */
  line: string;
  /** Messages still allowed in it. */
  tries_left: number | null;
  /** True when it goes on (the student already answered in it). */
  started: boolean;
}

/** A teaching session as POST /api/sessions and GET /api/sessions/<id> return it. The results
 * are typed in step 7.8. */
export interface TeachingSession {
  id: number;
  created_at: string;
  finished_at: string | null;
  plan: Plan;
  lessons: LessonMessage[];
  results: unknown;
  /** Open sessions only: {concept id: the detour Lino is leading into, or null} for each concept
   * taught (DEC-043). */
  detours?: Record<string, Detour | null>;
  /** Open sessions only: Lino Tries It's attempts, oldest first (DEC-042). */
  tries?: LinoTry[];
  /** The Knowledge Check before seatwork, once asked (DEC-031 item 3); null until then. */
  knowledge_check?: KnowledgeCheck | null;
}

/** The session's one Knowledge Check question and Lino's answer (`bybe/lessons/knowledge_check.py`). */
export interface KnowledgeCheck {
  concept_id: number;
  concept_title: string;
  question: string;
  /** Built only from what the student taught, or "you didn't teach me about that yet". */
  lino_answer: string;
  quotes: string[];
  taught: boolean;
  /** The id of the student's reply (a Teach Lino message), or null. */
  reply_id: number | null;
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
  /** The module the session is about (DEC-037). Missing in plans saved before step 7.9c. */
  module?: { id: number; title: string } | null;
}
