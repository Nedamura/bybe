// A teaching session (step 7.7, screen briefs 5 and 6): the plan, then the teaching frame with
// the Teach Lino chat, then finishing (Lino's seatwork).
//
// Each message the student sends is POST /api/sessions/<id>/lessons. The first message about a
// concept is the explanation; later ones are replies in the same conversation, which Lino hears
// together with the earlier turns (DEC-033 item 4). The session's messages come from
// GET /api/sessions/<id>, so an unfinished session continues where the student left off.
//
// The chat is the home of every lesson type (DEC-043): after each message the server says whether
// Lino leads the student into a detour (Jargon Buster on a word, Analogy Craft, or Lino Tries It,
// where the student picks the mistake in Lino's own attempt). The detour
// happens inside the same chat, between "↳ Detour" and "↩ Back to teaching" markers, and the one
// message box switches to it; "Skip this" goes back to the chat.

import { get, post, type ApiError } from "./api.js";
import { lastQuestion, splitReply } from "./chat_text.js";
import { backMarker, detourMarker, drawTicket, inSentence, jargonStage, skippedNote, ticketItem, understoodCard } from "./detour_view.js";
import { el, fill, lino, staticUrl } from "./dom.js";
import { required } from "./forms.js";
import { showXpMoment } from "./moments.js";
import { tryEntries } from "./tries_view.js";
import type { CardState, TermCard } from "./term_card.js";
import type { AnalogyNeeds, Detour, JargonNeeds, KnowledgeCheck, LessonMessage, LinoTry, PlannedLesson, TeachingSession, TopicState } from "./types.js";

const root = required<HTMLElement>("[data-session]");
const sessionId = Number(root.dataset.sessionId);
const MIN_WORDS = Number(root.dataset.minWords);
const REPLY_MIN_WORDS = Number(root.dataset.replyMinWords);
const MAX_WORDS = Number(root.dataset.maxWords);
const MAX_MESSAGES = Number(root.dataset.maxMessages);
// Teaching XP (DEC-029): this much per concept taught, for the first few concepts of a session
const XP_PER_LESSON = Number(root.dataset.xpPerLesson);
const XP_LESSONS_COUNTED = Number(root.dataset.xpLessonsCounted);
const JARGON_MAX_WORDS = Number(root.dataset.jargonMaxWords);
const ANALOGY_MAX_WORDS = Number(root.dataset.analogyMaxWords);

// The frame
const conceptTitle = required<HTMLElement>("[data-concept-title]", root);
const lessonMeta = required<HTMLElement>("[data-lesson-meta]", root);
const lessonCount = required<HTMLElement>("[data-lesson-count]", root);
const lessonBar = required<HTMLElement>("[data-lesson-bar]", root);
const linoImage = required<HTMLImageElement>("[data-lesson-lino]", root);
const nextButton = required<HTMLButtonElement>("[data-next]", root);
const finishButton = required<HTMLButtonElement>("[data-finish]", root);
const lessonProblem = required<HTMLElement>("[data-lesson-problem]", root);
// The Teach Lino area
const chat = required<HTMLOListElement>("[data-chat]", root);
const nap = required<HTMLElement>("[data-nap]", root);
const composer = required<HTMLFormElement>("[data-composer]", root);
const composerLabel = required<HTMLElement>("[data-composer-label]", root);
const messageBox = required<HTMLTextAreaElement>("[data-message]", root);
const messageProblem = required<HTMLElement>("[data-message-problem]", root);
const wordCount = required<HTMLElement>("[data-word-count]", root);
const sendButton = required<HTMLButtonElement>("[data-send]", root);
const skipButton = required<HTMLButtonElement>("[data-skip]", root);
const conversationDone = required<HTMLElement>("[data-conversation-done]", root);
const gotIt = required<HTMLElement>("[data-got-it]", root);
const gotItText = required<HTMLElement>("[data-got-it-text]", root);
// Finishing
const finishAsk = required<HTMLElement>("[data-finish-ask]", root);

let plan: PlannedLesson[] = [];
let index = 0;
// concept id -> messages, oldest first: the Teach Lino conversation and its detours' messages
const conversations = new Map<number, LessonMessage[]>();
const drafts = new Map<number, string>(); // concept id -> what the student was typing
// concept id -> the detour Lino is leading the student into now (DEC-043), as the server chose it
const detours = new Map<number, Detour | null>();
// concept id -> Lino Tries It's attempts, oldest first (DEC-042)
const tries = new Map<number, LinoTry[]>();
// "concept:word" -> how its term card was last shown, so a change (cracking, splitting) animates
const cardStates = new Map<string, CardState>();
// The session's Knowledge Check, once asked (DEC-031 item 3)
let knowledgeCheck: KnowledgeCheck | null = null;
let sending = false;

void load();

async function load(): Promise<void> {
  const begin = required<HTMLButtonElement>("[data-begin]", root);
  begin.disabled = true;
  const result = await get<TeachingSession>(`/api/sessions/${sessionId}`);
  if (!result.ok) {
    begin.disabled = false;
    begin.textContent = "Try again";
    begin.addEventListener("click", () => window.location.reload(), { once: true });
    return;
  }
  plan = result.data.plan.lessons;
  for (const message of result.data.lessons) {
    const messages = conversations.get(message.concept_id) ?? [];
    messages.push(message);
    conversations.set(message.concept_id, messages);
  }
  knowledgeCheck = result.data.knowledge_check ?? null;
  for (const [concept, detour] of Object.entries(result.data.detours ?? {})) {
    detours.set(Number(concept), detour);
  }
  for (const attempt of result.data.tries ?? []) {
    tries.set(attempt.concept_id, [...(tries.get(attempt.concept_id) ?? []), attempt]);
  }
  begin.disabled = false;
  begin.addEventListener("click", () => {
    // Continue at the last concept taught, or start at the first
    const taught = plan.map((lesson, position) => (messagesAbout(lesson).length > 0 ? position : -1));
    showStage("teach");
    showLesson(Math.max(0, ...taught));
  });
}

function showStage(stage: "plan" | "teach" | "check" | "finishing"): void {
  for (const section of root.querySelectorAll<HTMLElement>("[data-stage]")) {
    section.hidden = section.dataset.stage !== stage;
  }
  window.scrollTo({ top: 0 });
}

function messagesAbout(lesson: PlannedLesson): LessonMessage[] {
  return conversations.get(lesson.concept_id) ?? [];
}

/** The Teach Lino messages about a concept (detours' messages left out): they set the topic
 * guide, "Lino gets it", and the message limit. */
function teachMessages(lesson: PlannedLesson): LessonMessage[] {
  return messagesAbout(lesson).filter((message) => message.lesson_type === "feynman");
}

function current(): PlannedLesson {
  const lesson = plan[index];
  if (lesson === undefined) throw new Error("No lesson at this place in the plan");
  return lesson;
}

/** The detour Lino is leading the student into now for this concept, or null (the chat). */
function detourNow(lesson: PlannedLesson): Detour | null {
  return detours.get(lesson.concept_id) ?? null;
}

function triesAbout(lesson: PlannedLesson): LinoTry[] {
  return tries.get(lesson.concept_id) ?? [];
}

// ------------------------------------------------------------------ the frame

function lessonKind(lesson: PlannedLesson): string {
  if (lesson.needs_fixing) return "Needs fixing";
  if (lesson.reason === "review") return "Review";
  if (lesson.reason === "practice") return "Practice";
  return "New concept";
}

function showLesson(position: number): void {
  saveDraft();
  index = position;
  const lesson = current();
  lessonMeta.textContent = `${lesson.module_title} · ${lessonKind(lesson)}`;
  conceptTitle.textContent = lesson.concept_title;
  nextButton.hidden = index >= plan.length - 1;
  finishAsk.hidden = true;
  lessonProblem.hidden = true;
  nap.hidden = true;
  messageProblem.hidden = true;
  messageBox.value = drafts.get(lesson.concept_id) ?? "";
  showChat(lesson);
  showTopics(lesson);
  updateComposer();
  conceptTitle.focus({ preventScroll: true });
}

function setLino(mood: "curious" | "happy" | "thinking" | "sleepy" | "confused"): void {
  linoImage.src = staticUrl(`lino/${mood}.svg`);
}

// ------------------------------------------------------------------ the chat

/** Lino's reply, with what he repeats back (softer) set apart from his new question (on its own
 * line, highlighted), so the student can see at a glance what he is asking. */
function linoBubble(text: string): HTMLLIElement {
  const { recap, question, after } = splitReply(text);
  return el("li", { class: "chat__entry chat__entry--lino" },
    el("span", { class: "chat__who", text: lino() }),
    el("p", { class: "chat__text" },
      recap ? el("span", { class: question ? "chat__recap" : "", text: recap }) : null,
      question ? el("span", { class: "chat__question", text: question }) : null,
      after ? el("span", { class: "chat__after", text: ` ${after}` }) : null));
}

function studentBubble(text: string): HTMLLIElement {
  return el("li", { class: "chat__entry chat__entry--you" },
    el("span", { class: "chat__who", text: "You" }),
    el("p", { class: "chat__text", text }));
}

function thinkingBubble(): HTMLLIElement {
  return el("li", { class: "chat__entry chat__entry--lino chat__entry--thinking", attrs: { "aria-label": `${lino()} is thinking` } },
    el("span", { class: "chat__who", text: lino() }),
    el("p", { class: "chat__text" }, el("span", { class: "dots", attrs: { "aria-hidden": "true" } }, "•", "•", "•")));
}

interface ChatBlock {
  kind: "chat";
  message: LessonMessage;
}

interface DetourBlock {
  kind: "detour";
  type: "jargon" | "analogy" | "tries_it";
  term: string | null;
  messages: LessonMessage[];
  attempt?: LinoTry; // Lino Tries It's attempt, once written
  lead: string; // what Lino said to start it
  skipped: boolean;
  open: boolean; // Lino is waiting for the student's answer in it
}

type Skip = { kind: "jargon" | "analogy" | "tries_it"; term: string | null; line: string };

/** The conversation as blocks: Teach Lino messages, and detours (runs of one detour's messages,
 * skipped detours, and the one Lino is leading into now). */
function blocksFor(lesson: PlannedLesson): (ChatBlock | DetourBlock)[] {
  const blocks: (ChatBlock | DetourBlock)[] = [];
  // Messages and Lino's tries, in the order they happened
  const steps: (LessonMessage | LinoTry)[] = [...messagesAbout(lesson), ...triesAbout(lesson)]
    .sort((a, b) => a.created_at.localeCompare(b.created_at));
  for (const step of steps) {
    if (!("lesson_type" in step)) {
      // A try with no fitting format left nothing to show: the chat simply went on
      if (step.fits) {
        blocks.push({ kind: "detour", type: "tries_it", term: null, messages: [], attempt: step, lead: step.lead,
          skipped: step.skipped, open: false });
      }
      continue;
    }
    const message = step;
    const last = blocks.at(-1);
    if (message.lesson_type === "jargon" || message.lesson_type === "analogy") {
      const term = message.lesson_type === "jargon" ? (message.needs as unknown as JargonNeeds).term : null;
      if (last?.kind === "detour" && last.type === message.lesson_type && !last.skipped && sameWord(last.term, term)) {
        last.messages.push(message);
      } else {
        blocks.push({ kind: "detour", type: message.lesson_type, term, messages: [message],
          lead: String(message.needs.lead ?? ""), skipped: false, open: false });
      }
    } else {
      blocks.push({ kind: "chat", message });
    }
    const skipped = message.needs.skipped as Skip | undefined;
    if (skipped) {
      const latest = blocks.at(-1);
      if (latest?.kind === "detour" && latest.type === skipped.kind && sameWord(latest.term, skipped.term)) {
        latest.skipped = true; // skipped part-way through
      } else {
        blocks.push({ kind: "detour", type: skipped.kind, term: skipped.term, messages: [], lead: skipped.line,
          skipped: true, open: false });
      }
    }
  }
  const detour = detourNow(lesson);
  if (detour?.started) {
    const latest = blocks.at(-1);
    if (latest?.kind === "detour") latest.open = true;
  } else if (detour) {
    blocks.push({ kind: "detour", type: detour.kind, term: detour.term, messages: [],
      lead: detour.line, skipped: false, open: true });
  }
  return blocks;
}

function sameWord(a: string | null, b: string | null): boolean {
  return (a ?? "").toLowerCase() === (b ?? "").toLowerCase();
}

/** The question in Lino's latest Teach Lino reply, which waits while a detour happens. */
function pendingQuestion(lesson: PlannedLesson): string {
  const reply = teachMessages(lesson).at(-1)?.lino_reaction ?? lesson.lino_line;
  return lastQuestion(reply);
}

function showChat(lesson: PlannedLesson): void {
  // Lino opens with his line for this lesson, such as "Ooh, Primary keys! Can you teach me that one?"
  const entries: HTMLLIElement[] = [linoBubble(lesson.lino_line)];
  const blocks = blocksFor(lesson);
  const animations: (() => void)[] = [];
  blocks.forEach((block, place) => {
    const next = blocks[place + 1];
    if (block.kind === "chat") {
      entries.push(studentBubble(block.message.explanation));
      // When Lino leads into a detour right after this message, his own question waits for the
      // detour to end: here he only says what he took in (if anything; his lead line follows)
      const reply = block.message.lino_reaction;
      const recap = splitReply(reply).recap;
      if (next?.kind !== "detour") entries.push(linoBubble(reply));
      else if (recap) entries.push(linoBubble(recap));
      return;
    }
    if (block.type === "tries_it" && !block.attempt) {
      // Lino is writing his attempt: only "…" until it is there, so he never announces a try he
      // then can't make (no marker or lead line yet)
      entries.push(thinkingBubble());
      void startTry(lesson);
      return;
    }
    entries.push(...detourEntries(lesson, block, animations));
    if (!block.open && next?.kind !== "detour") {
      entries.push(backMarker());
      const question = pendingQuestion(lesson);
      if (next === undefined && question) entries.push(linoBubble(`Okay, back to ${inSentence(lesson.concept_title)}! ${question}`));
    }
  });
  fill(chat, ...entries);
  for (const ticket of chat.querySelectorAll<HTMLElement>(".ticket")) drawTicket(ticket);
  if (animations.length > 0) requestAnimationFrame(() => requestAnimationFrame(() => animations.forEach((run) => run())));
  const nameField = chat.querySelector<HTMLInputElement>("#analogy-name");
  nameField?.addEventListener("input", () => {
    messageProblem.hidden = true;
    nameField.classList.toggle("ticket__name--set", nameField.value.trim() !== "");
    updateWordCount();
  });
  setLino(messagesAbout(lesson).length > 0 ? "happy" : "curious");
}

/** A detour's entries: its marker, Lino's line, the card or ticket, its messages, and "What Lino
 * understood". A term card whose state changed since it was last shown animates (cracks or
 * splits) once it is on the page. */
function detourEntries(lesson: PlannedLesson, block: DetourBlock, animations: (() => void)[]): HTMLLIElement[] {
  const entries: HTMLLIElement[] = [];
  const labels = { jargon: `Jargon Buster · ${block.term ?? ""}`, analogy: "Analogy Craft", tries_it: `${lino()} Tries It` };
  entries.push(detourMarker(labels[block.type]));
  if (block.lead) entries.push(linoBubble(block.lead));
  if (block.type === "tries_it") {
    if (block.attempt) {
      const attempt = block.attempt;
      entries.push(...tryEntries(attempt, {
        bubble: linoBubble,
        open: block.open,
        onPick: picking ? null : (choice) => void pickMistake(lesson, attempt, choice),
        onSkip: () => void skipDetour(),
      }));
    }
    if (block.skipped) entries.push(skippedNote());
    return entries;
  }
  if (block.type === "jargon") {
    const term = block.term ?? "";
    const busted = block.messages.find((message) => (message.needs as unknown as JargonNeeds).understood);
    const state: CardState = busted ? "busted" : block.messages.length > 0 ? "cracked" : "whole";
    const key = `${lesson.concept_id}:${term.toLowerCase()}`;
    const shown = cardStates.get(key);
    const { item, card } = jargonStage(term, shown && shown !== state ? shown : state);
    animations.push(() => card.layout()); // measured once it is on the page, with its font
    if (shown && shown !== state) animations.push(() => card.setState(state));
    cardStates.set(key, state);
    item.dataset.cardKey = key;
    activeCards.set(key, card);
    entries.push(item);
  } else {
    const first = block.messages[0]?.needs as unknown as AnalogyNeeds | undefined;
    const withPairs = block.messages.map((message) => (message.needs as unknown as AnalogyNeeds).pairs).filter((pairs) => pairs.length > 0);
    entries.push(ticketItem(lesson.concept_title, first ? first.analogy : block.open ? null : "", withPairs.at(-1) ?? []).item);
  }
  for (const message of block.messages) {
    entries.push(studentBubble(message.explanation), linoBubble(message.lino_reaction));
    const needs = message.needs as unknown as JargonNeeds;
    if (message.lesson_type === "jargon" && needs.understood) entries.push(understoodCard(needs.term, needs.what_lino_understood));
  }
  if (block.skipped) entries.push(skippedNote());
  return entries;
}

// The term cards on the page, by "concept:word", so sending can crack the open one at once
const activeCards = new Map<string, TermCard>();

// ------------------------------------------------------------------ Lino Tries It (DEC-042)

const startingTries = new Set<number>(); // concept ids whose attempt is being written
let picking = false;

/** Ask the server for Lino's attempt (one Gemini request), once, when the detour starts. */
async function startTry(lesson: PlannedLesson): Promise<void> {
  if (startingTries.has(lesson.concept_id)) return;
  startingTries.add(lesson.concept_id);
  setLino("thinking");
  const result = await post<{ try: LinoTry; detour: Detour | null }>(`/api/sessions/${sessionId}/tries`, {
    concept_id: lesson.concept_id,
  });
  startingTries.delete(lesson.concept_id);
  if (!result.ok) {
    if (result.error.code === "LINO_UNAVAILABLE") {
      nap.hidden = false;
      setLino("sleepy");
      // He can try again on the next visit; for now, back to the chat
      return;
    }
    detours.set(lesson.concept_id, null);
  } else {
    tries.set(lesson.concept_id, [...triesAbout(lesson), result.data.try]);
    detours.set(lesson.concept_id, result.data.detour);
  }
  if (current().concept_id === lesson.concept_id) {
    showChat(lesson);
    updateComposer();
    chat.lastElementChild?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }
}

/** The student picks the part they think is Lino's mistake; the server checks it. */
async function pickMistake(lesson: PlannedLesson, attempt: LinoTry, choice: number): Promise<void> {
  if (picking) return;
  picking = true;
  const result = await post<{ right: boolean; try: LinoTry; detour: Detour | null }>(
    `/api/sessions/${sessionId}/tries/${attempt.id}/pick`, { choice });
  picking = false;
  if (!result.ok) {
    messageProblem.textContent = result.error.message;
    messageProblem.hidden = false;
    return;
  }
  tries.set(lesson.concept_id, triesAbout(lesson).map((item) => (item.id === attempt.id ? result.data.try : item)));
  detours.set(lesson.concept_id, result.data.detour);
  showChat(lesson);
  setLino(result.data.right ? "happy" : "confused");
  updateComposer();
  chat.lastElementChild?.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

// ------------------------------------------------------------------ the topic guide (DEC-035)

const topicGuide = required<HTMLElement>("[data-topic-guide]", root);
const topicList = required<HTMLUListElement>("[data-topics]", root);
const TOPIC_WORDS: Record<TopicState, string> = {
  not_yet: "not yet",
  mentioned: "mentioned",
  explained: "explained",
};

/** The concept's topics, coloured by how far the conversation has taught each one. The states
 * come from Lino's latest reply about this concept; before any, every topic is "not yet". */
function showTopics(lesson: PlannedLesson): void {
  const states = teachMessages(lesson).at(-1)?.needs.topics ?? {};
  const topics = lesson.key_terms ?? Object.keys(states);
  topicGuide.hidden = topics.length === 0;
  fill(
    topicList,
    ...topics.map((topic) => {
      const state = states[topic] ?? "not_yet";
      return el("li", {
        class: `topic topic--${state}`,
        text: topic,
        attrs: { "aria-label": `${topic}: ${TOPIC_WORDS[state]}` },
      });
    }),
  );
  showUnderstanding(lesson);
}

// ------------------------------------------------------------------ Lino's understanding (DEC-044)
// The bar at the top shows how much of the concept Lino understands, not how many lessons are
// left: it starts empty and grows with the topic guide (an explained topic counts fully, a
// mentioned one half), and it is full only when Lino gets it. A concept without topics fills
// when he gets it. A session started before DEC-044 with several concepts still names the lesson.

const lessonProgress = lessonBar.closest<HTMLElement>(".lesson__progress");
const lessonMeter = lessonBar.parentElement; // the bar, with role="progressbar"

function understanding(lesson: PlannedLesson): number {
  if (linoGetsIt(lesson)) return 100;
  const states = teachMessages(lesson).at(-1)?.needs.topics ?? {};
  const topics = lesson.key_terms ?? Object.keys(states);
  if (topics.length === 0) return 0;
  const score = topics.reduce((sum, topic) => sum + ({ explained: 1, mentioned: 0.5, not_yet: 0 }[states[topic] ?? "not_yet"]), 0);
  return Math.min(Math.round((score / topics.length) * 100), 95); // full only when he gets it
}

function showUnderstanding(lesson: PlannedLesson): void {
  const percent = understanding(lesson);
  const label = `${lino()}'s understanding`;
  lessonCount.textContent = plan.length > 1 ? `Lesson ${index + 1} of ${plan.length} · ${label}` : label;
  lessonBar.style.width = `${percent}%`;
  lessonProgress?.classList.toggle("lesson__progress--full", percent === 100);
  lessonMeter?.setAttribute("aria-valuenow", String(percent));
}

// ------------------------------------------------------------------ the message box

function countWords(text: string): number {
  const trimmed = text.trim();
  return trimmed === "" ? 0 : trimmed.split(/\s+/).length;
}

/** The fewest and most words the message box takes now: a Teach Lino message, or the detour's. */
function limitsNow(): { minimum: number; maximum: number } {
  const detour = detourNow(current());
  if (detour?.kind === "jargon") return { minimum: REPLY_MIN_WORDS, maximum: JARGON_MAX_WORDS };
  if (detour?.kind === "analogy") return { minimum: REPLY_MIN_WORDS, maximum: ANALOGY_MAX_WORDS };
  return { minimum: messagesAbout(current()).length > 0 ? REPLY_MIN_WORDS : MIN_WORDS, maximum: MAX_WORDS };
}

/** True when Lino said he gets the concept after the latest Teach Lino message about it. The
 * server decides this (all topics explained, no wrong idea); the page only shows it. */
function linoGetsIt(lesson: PlannedLesson): boolean {
  return teachMessages(lesson).at(-1)?.needs.lino_gets_it === true;
}

function updateComposer(): void {
  const lesson = current();
  const detour = detourNow(lesson);
  const sent = teachMessages(lesson).length;
  const left = MAX_MESSAGES - sent;
  const getsIt = linoGetsIt(lesson) && !detour;
  const lastConcept = index >= plan.length - 1;
  const trying = detour?.kind === "tries_it";
  composer.hidden = (left <= 0 && !detour) || trying;
  conversationDone.hidden = left > 0 || getsIt || detour !== null;
  // When Lino gets it, the conversation can end: point to the next step, but let the student
  // add more if they want (nothing is locked)
  gotIt.hidden = !getsIt;
  gotItText.textContent =
    (lastConcept ? "Finish the session whenever you're ready." : "Move on to the next concept whenever you're ready.") +
    (left > 0 ? " You can still add more below." : "");
  nextButton.classList.toggle("button--ready", getsIt && !lastConcept);
  finishButton.classList.toggle("button--ready", getsIt && lastConcept);
  composer.classList.toggle("composer--detour", detour !== null);
  skipButton.hidden = detour === null || trying;
  if (detour?.kind === "jargon") {
    composerLabel.textContent = `Explain "${detour.term ?? ""}" to ${lino()} in a sentence or two`;
    messageBox.placeholder = "Explain the term in plain language…";
    sendButton.textContent = `Send to ${lino()}`;
  } else if (detour?.kind === "analogy") {
    composerLabel.textContent = detour.started ? `Answer ${lino()}` : "How do they work the same way?";
    messageBox.placeholder = detour.started ? "Write your answer…" : "Describe what the two have in common…";
    sendButton.textContent = `Send to ${lino()}`;
  } else {
    composerLabel.textContent = sent === 0 ? `Explain it to ${lino()}` : getsIt ? "Add more (optional)" : `Answer ${lino()}`;
    messageBox.placeholder =
      sent === 0 ? "Explain it in your own words…" : getsIt ? "Anything else to add?" : "Write your answer…";
    sendButton.textContent = sent === 0 ? `Send to ${lino()}` : "Send reply";
  }
  updateWordCount();
  updateDevPanel();
}

function analogyNameField(): HTMLInputElement | null {
  return chat.querySelector<HTMLInputElement>("#analogy-name");
}

function updateWordCount(): void {
  const words = countWords(messageBox.value);
  const { minimum, maximum } = limitsNow();
  const detour = detourNow(current());
  const sent = teachMessages(current()).length;
  const left = MAX_MESSAGES - sent;
  // Counters only when they help (DEC-037 item 6): while the text is too short or too long, and
  // on the last reply. The limit never reads like a quota to fill
  const counted = `${words} ${words === 1 ? "word" : "words"}`;
  const parts = [
    words === 0 && messagesAbout(current()).length === 0 ? `At least ${minimum} words` : "", // the first message only
    words > 0 && words < minimum ? `${counted} · at least ${minimum}` : "",
    words > maximum ? `${counted} · at most ${maximum}` : "",
    !detour && sent > 0 && left === 1 ? "Last reply" : "",
  ].filter(Boolean);
  wordCount.textContent = parts.join(" · ");
  // Analogy Craft needs its name on the ticket before the first message
  const nameField = analogyNameField();
  const unnamed = nameField !== null && nameField.value.trim() === "";
  sendButton.disabled = sending || words < minimum || words > maximum || unnamed;
  if (isDevCommand(messageBox.value)) {
    wordCount.textContent = "";
    sendButton.disabled = sending; // /devoptions is a command, not a message
  }
}

function saveDraft(): void {
  const lesson = plan[index];
  if (lesson) drafts.set(lesson.concept_id, messageBox.value);
}

messageBox.addEventListener("input", () => {
  messageProblem.hidden = true;
  updateWordCount();
});

// Ctrl+Enter (or Cmd+Enter) sends, as in many chat apps
messageBox.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    composer.requestSubmit();
  }
});

composer.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!sendButton.disabled) void send();
});

async function send(): Promise<void> {
  if (isDevCommand(messageBox.value)) {
    handleDevCommand(messageBox.value); // never sent to Lino
    return;
  }
  const lesson = current();
  const detour = detourNow(lesson);
  const text = messageBox.value;
  const nameField = analogyNameField();
  sending = true;
  messageBox.disabled = true;
  if (nameField) nameField.readOnly = true;
  updateWordCount();
  messageProblem.hidden = true;
  nap.hidden = true;

  // Show the message at once, with Lino thinking under it; a term card cracks while he reads
  const mine = studentBubble(text.trim());
  const thinking = thinkingBubble();
  chat.append(mine, thinking);
  setLino("thinking");
  if (detour?.kind === "jargon") {
    const key = `${lesson.concept_id}:${(detour.term ?? "").toLowerCase()}`;
    if (cardStates.get(key) === "whole") {
      activeCards.get(key)?.setState("cracked");
      cardStates.set(key, "cracked");
    }
  }
  thinking.scrollIntoView({ block: "nearest", behavior: "smooth" });

  const body: Record<string, unknown> = { concept_id: lesson.concept_id, explanation: text };
  if (detour) body.lesson_type = detour.kind;
  if (detour?.kind === "analogy" && nameField) body.analogy = nameField.value;
  const result = await post<LessonMessage>(`/api/sessions/${sessionId}/lessons`, body);

  sending = false;
  messageBox.disabled = false;
  if (nameField) nameField.readOnly = false;
  if (!result.ok) {
    mine.remove();
    thinking.remove();
    showSendProblem(result.error);
    updateWordCount();
    return;
  }

  const message = result.data;
  conversations.set(lesson.concept_id, [...messagesAbout(lesson), message]);
  detours.set(lesson.concept_id, message.detour ?? null);
  messageBox.value = "";
  drafts.delete(lesson.concept_id);
  showChat(lesson); // the server saved the tidied text; the chat shows that, and any detour
  setLino(message.lesson_type === "jargon" && !(message.needs as unknown as JargonNeeds).understood ? "confused" : "happy");
  showTopics(lesson);
  updateComposer();
  chat.lastElementChild?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  if (!composer.hidden) (analogyNameField() ?? messageBox).focus({ preventScroll: true });
  const repliesLeft = MAX_MESSAGES - teachMessages(lesson).length;
  if (message.lesson_type === "feynman" && (linoGetsIt(lesson) || repliesLeft <= 0)) void celebrate(lesson);
}

function showSendProblem(error: ApiError): void {
  if (error.code === "LINO_UNAVAILABLE") {
    nap.hidden = false; // the message stays in the box, so the student can send it again
    setLino("sleepy");
    return;
  }
  setLino(messagesAbout(current()).length > 0 ? "happy" : "curious");
  if (error.code === "CONVERSATION_FULL") {
    updateComposer();
    return;
  }
  if (error.code === "NO_FOLLOW_UP") {
    // The detour is no longer there (another tab, say): back to the chat
    detours.set(current().concept_id, null);
    showChat(current());
    updateComposer();
  }
  if (error.code === "OFF_TOPIC" || error.code === "NOT_ENGLISH") setLino("confused");
  messageProblem.textContent = error.message; // every refusal is a friendly sentence
  messageProblem.hidden = false;
  messageBox.focus();
}

// "Skip this": back to the chat without answering the detour (DEC-043 item 3)
skipButton.addEventListener("click", () => void skipDetour());

async function skipDetour(): Promise<void> {
  const lesson = current();
  const detour = detourNow(lesson);
  if (!detour || sending) return;
  skipButton.disabled = true;
  const result = await post<{ detour: Detour | null }>(`/api/sessions/${sessionId}/detours/skip`, {
    concept_id: lesson.concept_id,
  });
  skipButton.disabled = false;
  if (!result.ok) {
    messageProblem.textContent = result.error.message;
    messageProblem.hidden = false;
    return;
  }
  // Mark the skip as the server did (on the try, or on the latest message), so the chat shows it
  const openTry = triesAbout(lesson).at(-1);
  const messages = messagesAbout(lesson);
  const latest = messages.at(-1);
  if (detour.kind === "tries_it" && detour.started && openTry) {
    openTry.skipped = true;
  } else if (latest) {
    const block = blocksFor(lesson).at(-1);
    const line = block?.kind === "detour" ? block.lead : detour.line;
    latest.needs = { ...latest.needs, skipped: { kind: detour.kind, term: detour.term, line } };
  }
  detours.set(lesson.concept_id, result.data.detour);
  messageBox.value = "";
  messageProblem.hidden = true;
  showChat(lesson);
  updateComposer();
  messageBox.focus();
}

// ------------------------------------------------------------------ next and finish

nextButton.addEventListener("click", () => goToNext());

function goToNext(): void {
  if (index >= plan.length - 1) return;
  const leaving = current();
  showLesson(index + 1);
  void celebrate(leaving);
}

// ------------------------------------------------------------------ the "+10 XP" moment

/** The "+10 XP" moment when a concept's lesson ends (DEC-042 item 6): once per concept, and only
 * for the concepts that earn teaching XP (the first XP_LESSONS_COUNTED taught in the session).
 * The XP itself is added when the session is finished; this shows it as it is earned. */
async function celebrate(lesson: PlannedLesson): Promise<void> {
  const shown = shownMoments();
  if (shown.includes(lesson.concept_id) || !earnsTeachingXp(lesson)) return;
  saveShownMoments([...shown, lesson.concept_id]);
  await showXpMoment(XP_PER_LESSON, lesson.concept_title);
}

/** Is this concept one of the first XP_LESSONS_COUNTED taught in the session (by its first
 * message)? */
function earnsTeachingXp(lesson: PlannedLesson): boolean {
  const firstMessage = (concept: number) => conversations.get(concept)?.[0]?.id ?? Infinity;
  const taught = [...conversations.keys()]
    .filter((concept) => (conversations.get(concept)?.length ?? 0) > 0)
    .sort((a, b) => firstMessage(a) - firstMessage(b));
  const place = taught.indexOf(lesson.concept_id);
  return place !== -1 && place < XP_LESSONS_COUNTED;
}

const MOMENTS_KEY = `bybe.xp-moments.${sessionId}`;

function shownMoments(): number[] {
  try {
    const saved: unknown = JSON.parse(sessionStorage.getItem(MOMENTS_KEY) ?? "[]");
    return Array.isArray(saved) ? saved.filter((item): item is number => typeof item === "number") : [];
  } catch {
    return [];
  }
}

function saveShownMoments(concepts: number[]): void {
  try {
    sessionStorage.setItem(MOMENTS_KEY, JSON.stringify(concepts));
  } catch {
    // Storage can be blocked; the moment may then show again after a reload
  }
}

finishButton.addEventListener("click", () => askToFinish());

function askToFinish(): void {
  const taught = plan.filter((lesson) => messagesAbout(lesson).length > 0).length;
  const finishText = required<HTMLElement>("[data-finish-text]", root);
  const confirm = required<HTMLButtonElement>("[data-finish-confirm]", root);
  if (taught === 0) {
    finishText.textContent = `Teach ${lino()} at least one concept before finishing.`;
    confirm.hidden = true;
  } else {
    const untaught = plan.length - taught;
    finishText.textContent =
      `Finish now? ${lino()} will do his seatwork on the ${taught} ${taught === 1 ? "concept" : "concepts"} you taught.` +
      (untaught > 0 ? ` The other ${untaught} can wait for another session.` : "");
    confirm.hidden = false;
  }
  finishAsk.hidden = false;
  finishAsk.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

required<HTMLButtonElement>("[data-finish-cancel]", root).addEventListener("click", () => {
  finishAsk.hidden = true;
});

// Finishing goes through the Knowledge Check first (it is optional), then seatwork
required<HTMLButtonElement>("[data-finish-confirm]", root).addEventListener("click", () => openCheck());

async function finish(): Promise<void> {
  saveDraft();
  showStage("finishing");
  const progress = showSeatworkProgress();
  const result = await post<TeachingSession>(`/api/sessions/${sessionId}/finish`);
  if (result.ok) {
    await progress.done();
    window.location.reload(); // the finished session's page shows the results (step 7.8)
    return;
  }
  progress.stop();
  // Nothing is lost: the session stays open and can be finished later
  showStage("teach");
  finishAsk.hidden = true;
  lessonProblem.textContent =
    result.error.code === "LINO_UNAVAILABLE"
      ? `${lino()} is taking a nap, so he can't do his seatwork right now. Your lessons are saved: try finishing again in a few minutes.`
      : result.error.message;
  lessonProblem.hidden = false;
  if (result.error.code === "LINO_UNAVAILABLE") setLino("sleepy");
}

// ------------------------------------------------------------------ Knowledge Check (DEC-031 item 3)
// After "Finish", before seatwork: the student may ask Lino one question about a concept they
// taught (Figma "Session · Knowledge Check"). He answers only from what they taught him; they can
// reply once to fix it (a Teach Lino message that counts for seatwork), or go on to seatwork.

const CHECK_MIN_WORDS = Number(root.dataset.checkMinWords);
const CHECK_MAX_WORDS = Number(root.dataset.checkMaxWords);
const checkLino = required<HTMLImageElement>("[data-check-lino]", root);
const checkConceptName = required<HTMLElement>("[data-check-concept]", root);
const checkAsk = required<HTMLFormElement>("[data-check-ask]", root);
const checkConcepts = required<HTMLElement>("[data-check-concepts]", root);
const checkQuestion = required<HTMLTextAreaElement>("[data-check-question]", root);
const checkProblem = required<HTMLElement>("[data-check-problem]", root);
const checkSend = required<HTMLButtonElement>("[data-check-send]", root);
const checkAnswer = required<HTMLElement>("[data-check-answer]", root);
const checkQuestionCard = required<HTMLElement>("[data-check-question-card]", root);
const checkAsked = required<HTMLElement>("[data-check-asked]", root);
const checkLinoAnswer = required<HTMLElement>("[data-check-lino-answer]", root);
const checkAnswerActions = required<HTMLElement>("[data-check-answer-actions]", root);
const checkReply = required<HTMLFormElement>("[data-check-reply]", root);
const checkReplyBox = required<HTMLTextAreaElement>("[data-check-reply-box]", root);
const checkReplyProblem = required<HTMLElement>("[data-check-reply-problem]", root);
const checkReplySend = required<HTMLButtonElement>("[data-check-reply-send]", root);
const checkNap = required<HTMLElement>("[data-check-nap]", root);
let checkConceptId: number | null = null;

function setCheckLino(mood: "curious" | "happy" | "thinking" | "sleepy" | "confused"): void {
  checkLino.src = staticUrl(`lino/${mood}.svg`);
}

function taughtLessons(): PlannedLesson[] {
  return plan.filter((lesson) => messagesAbout(lesson).length > 0);
}

/** Show the Knowledge Check: the question form, or Lino's answer if it was already asked. After
 * a reply, it has been used up, so seatwork starts. */
function openCheck(): void {
  saveDraft();
  finishAsk.hidden = true;
  const taught = taughtLessons();
  if (taught.length === 0) return;
  if (knowledgeCheck?.reply_id) {
    void finish();
    return;
  }
  showStage("check");
  checkNap.hidden = true;
  if (knowledgeCheck) showCheckAnswer(knowledgeCheck);
  else showAskForm(taught);
}

function showAskForm(taught: PlannedLesson[]): void {
  checkAsk.hidden = false;
  checkAnswer.hidden = true;
  checkConceptName.hidden = true;
  checkProblem.hidden = true;
  setCheckLino("curious");
  if (!taught.some((lesson) => lesson.concept_id === checkConceptId)) checkConceptId = taught[0]?.concept_id ?? null;
  // The concepts taught in this session, as a choice of one (Figma: tabs)
  fill(checkConcepts, ...taught.map((lesson) => {
    const chip = el("button", {
      class: "check__chip",
      text: lesson.concept_title,
      attrs: { type: "button", role: "radio", "aria-checked": String(lesson.concept_id === checkConceptId) },
    });
    chip.addEventListener("click", () => {
      checkConceptId = lesson.concept_id;
      for (const other of checkConcepts.children) other.setAttribute("aria-checked", String(other === chip));
    });
    return chip;
  }));
  // One concept in the session (DEC-044): nothing to choose, so no tabs
  const single = taught.length === 1;
  checkConcepts.hidden = single;
  const tabsLabel = document.getElementById("check-concepts-label");
  if (tabsLabel) tabsLabel.hidden = single;
  checkConceptName.textContent = single ? taught[0]?.concept_title ?? "" : "";
  checkConceptName.hidden = !single;
  updateCheckSend();
  checkQuestion.focus({ preventScroll: true });
}

function updateCheckSend(): void {
  const words = countWords(checkQuestion.value);
  checkSend.disabled = sending || words < CHECK_MIN_WORDS || words > CHECK_MAX_WORDS;
  const replyWords = countWords(checkReplyBox.value);
  checkReplySend.disabled = sending || replyWords < REPLY_MIN_WORDS || replyWords > MAX_WORDS;
}

checkQuestion.addEventListener("input", () => {
  checkProblem.hidden = true;
  updateCheckSend();
});
checkReplyBox.addEventListener("input", () => {
  checkReplyProblem.hidden = true;
  updateCheckSend();
});

checkAsk.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!checkSend.disabled) void askLino();
});

async function askLino(): Promise<void> {
  if (checkConceptId === null) return;
  sending = true;
  checkQuestion.disabled = true;
  updateCheckSend();
  checkProblem.hidden = true;
  checkNap.hidden = true;
  checkSend.textContent = `${lino()} is thinking…`;
  setCheckLino("thinking");

  const result = await post<KnowledgeCheck>(`/api/sessions/${sessionId}/knowledge-check`, {
    concept_id: checkConceptId,
    question: checkQuestion.value,
  });

  sending = false;
  checkQuestion.disabled = false;
  checkSend.textContent = `Ask ${lino()}`;
  if (!result.ok) {
    showCheckProblem(result.error, checkProblem);
    updateCheckSend();
    return;
  }
  knowledgeCheck = result.data;
  showCheckAnswer(result.data);
}

function showCheckAnswer(check: KnowledgeCheck): void {
  checkAsk.hidden = true;
  checkAnswer.hidden = false;
  checkConceptName.textContent = check.concept_title;
  checkConceptName.hidden = false;
  checkAsked.textContent = check.question;
  checkLinoAnswer.textContent = check.lino_answer;
  checkQuestionCard.hidden = false;
  checkAnswerActions.hidden = false;
  checkReply.hidden = true;
  setCheckLino(check.taught ? "happy" : "confused");
}

required<HTMLButtonElement>("[data-check-reply-open]", root).addEventListener("click", () => {
  // Figma "Reply to Lino": his answer stays, the question makes room for the reply
  checkQuestionCard.hidden = true;
  checkAnswerActions.hidden = true;
  checkReply.hidden = false;
  checkReplyProblem.hidden = true;
  updateCheckSend();
  checkReplyBox.focus();
});

checkReply.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!checkReplySend.disabled) void sendCheckReply();
});

async function sendCheckReply(): Promise<void> {
  sending = true;
  checkReplyBox.disabled = true;
  updateCheckSend();
  checkReplyProblem.hidden = true;
  checkNap.hidden = true;
  checkReplySend.textContent = `${lino()} is reading…`;
  setCheckLino("thinking");

  const result = await post<LessonMessage>(`/api/sessions/${sessionId}/knowledge-check/reply`, {
    explanation: checkReplyBox.value,
  });

  sending = false;
  checkReplyBox.disabled = false;
  checkReplySend.textContent = "Send and continue";
  if (!result.ok) {
    showCheckProblem(result.error, checkReplyProblem);
    updateCheckSend();
    return;
  }
  const message = result.data;
  conversations.set(message.concept_id, [...(conversations.get(message.concept_id) ?? []), message]);
  if (knowledgeCheck) knowledgeCheck = { ...knowledgeCheck, reply_id: message.id };
  void finish();
}

function showCheckProblem(error: ApiError, where: HTMLElement): void {
  if (error.code === "LINO_UNAVAILABLE") {
    checkNap.hidden = false; // what they wrote stays in the box
    setCheckLino("sleepy");
    return;
  }
  setCheckLino("confused");
  where.textContent = error.message; // every refusal is a friendly sentence
  where.hidden = false;
}

required<HTMLButtonElement>("[data-check-skip]", root).addEventListener("click", () => void finish());
for (const button of root.querySelectorAll<HTMLButtonElement>("[data-check-continue]")) {
  button.addEventListener("click", () => void finish());
}

// ------------------------------------------------------------------ seatwork progress (Figma)
// Grading is one request for the whole session, so there is no real per-concept progress: the
// list moves on as time passes, the last concept waits as "Answering" until the results are back,
// and then all are ticked.

type RowState = "queued" | "answering" | "answered";
const SEATWORK_STEP_MS = 2600;
const STATE_WORDS: Record<RowState, string> = { queued: "Queued", answering: "Answering", answered: "Answered" };
const seatworkCount = required<HTMLElement>("[data-seatwork-count]", root);
const seatworkBar = required<HTMLElement>("[data-seatwork-bar]", root);
const seatworkList = required<HTMLOListElement>("[data-seatwork-list]", root);
const seatworkFoot = required<HTMLElement>("[data-seatwork-foot]", root);

interface SeatworkProgress {
  /** Tick every concept, show it for a moment, then resolve. */
  done(): Promise<void>;
  stop(): void;
}

function showSeatworkProgress(): SeatworkProgress {
  const taught = taughtLessons();
  const states: RowState[] = taught.map((_, place) => (place === 0 ? "answering" : "queued"));
  let current = 0;

  const render = (finished: boolean) => {
    const answered = states.filter((state) => state === "answered").length;
    seatworkCount.textContent = `${answered} of ${states.length} answered`;
    fill(seatworkBar, ...states.map((state) => el("span", { class: `seatwork__segment seatwork__segment--${state}` })));
    fill(seatworkList, ...taught.map((lesson, place) => {
      const state = states[place] ?? "queued";
      return el("li", { class: `seatwork__row seatwork__row--${state}` },
        el("span", { class: "seatwork__icon", attrs: { "aria-hidden": "true" } },
          el("img", { attrs: { src: staticUrl(`knowledge/${state}.svg`), width: "24", height: "24", alt: "" } })),
        el("span", { class: "seatwork__concept" },
          el("strong", { text: lesson.concept_title }),
          el("span", { class: "seatwork__number", text: `Concept ${String(place + 1).padStart(2, "0")}` })),
        el("span", { class: "seatwork__state", text: STATE_WORDS[state] }));
    }));
    seatworkFoot.textContent = finished
      ? "All answered. Getting your results ready…"
      : `Updates as ${lino()} works through each concept.`;
  };

  render(false);
  const timer = window.setInterval(() => {
    if (current >= states.length - 1) return; // the last one waits for the results
    states[current] = "answered";
    current += 1;
    states[current] = "answering";
    render(false);
  }, SEATWORK_STEP_MS);

  return {
    stop: () => window.clearInterval(timer),
    done: async () => {
      window.clearInterval(timer);
      states.fill("answered");
      render(true);
      await new Promise((resolve) => window.setTimeout(resolve, 900));
    },
  };
}

// ------------------------------------------------------------------ dev options (/devoptions)
// Typing /devoptions in the message box opens a panel that starts any detour on the current
// concept at once (real Gemini requests; Lino's rules and limits skipped), to test lesson types
// without teaching until one comes. Only while the server runs in debug mode (data-dev-tools); the
// server refuses the panel's requests otherwise. "/devoptions off" or "Hide" closes it.

const DEV_TOOLS = root.dataset.devTools === "on";
const DEV_KEY = "bybe.devoptions";
const devPanel = root.querySelector<HTMLElement>("[data-dev-panel]");
let devTermConcept: number | null = null; // the concept whose topic fills the word field

function isDevCommand(text: string): boolean {
  const command = text.trim().toLowerCase();
  return command === "/devoptions" || command === "/devoptions off";
}

function devUnlocked(): boolean {
  try {
    return sessionStorage.getItem(DEV_KEY) === "on";
  } catch {
    return false;
  }
}

function setDevUnlocked(on: boolean): void {
  try {
    if (on) sessionStorage.setItem(DEV_KEY, "on");
    else sessionStorage.removeItem(DEV_KEY);
  } catch {
    // Storage can be blocked; the panel then stays open only until the page is left
  }
}

function handleDevCommand(text: string): void {
  const off = text.trim().toLowerCase() === "/devoptions off";
  messageBox.value = "";
  if (!DEV_TOOLS || !devPanel) {
    messageProblem.textContent = "Dev options aren't available here.";
    messageProblem.hidden = false;
    updateWordCount();
    return;
  }
  setDevUnlocked(!off);
  updateDevPanel();
  updateWordCount();
  if (!off) devPanel.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

function updateDevPanel(): void {
  if (!devPanel) return;
  devPanel.hidden = !(DEV_TOOLS && devUnlocked());
  if (devPanel.hidden || plan.length === 0) return;
  const lesson = current();
  const hasMessage = messagesAbout(lesson).length > 0;
  for (const button of devPanel.querySelectorAll<HTMLButtonElement>("[data-dev-start]")) {
    button.disabled = !hasMessage || sending;
  }
  required<HTMLElement>("[data-dev-text]", devPanel).textContent = hasMessage
    ? `Start a detour now on this concept, whatever ${lino()}'s state.`
    : "Send one message about this concept first, then start any detour.";
  const term = required<HTMLInputElement>("[data-dev-term]", devPanel);
  if (devTermConcept !== lesson.concept_id) {
    devTermConcept = lesson.concept_id;
    term.value = lesson.key_terms?.[0] ?? "";
  }
  required<HTMLButtonElement>("[data-dev-check]", devPanel).disabled = !plan.some((item) => messagesAbout(item).length > 0);
}

if (devPanel) {
  const devProblem = required<HTMLElement>("[data-dev-problem]", devPanel);
  required<HTMLButtonElement>("[data-dev-close]", devPanel).addEventListener("click", () => {
    setDevUnlocked(false);
    updateDevPanel();
  });
  required<HTMLButtonElement>("[data-dev-check]", devPanel).addEventListener("click", () => openCheck());
  for (const button of devPanel.querySelectorAll<HTMLButtonElement>("[data-dev-start]")) {
    button.addEventListener("click", () => void startDevDetour(button.dataset.devStart ?? "", devProblem));
  }
}

async function startDevDetour(kind: string, problem: HTMLElement): Promise<void> {
  if (!devPanel) return;
  const lesson = current();
  problem.hidden = true;
  const format = devPanel.querySelector<HTMLInputElement>("input[name=dev-format]:checked")?.value ?? "";
  const result = await post<{ detour: Detour | null }>(`/api/sessions/${sessionId}/dev/detour`, {
    concept_id: lesson.concept_id,
    kind,
    term: required<HTMLInputElement>("[data-dev-term]", devPanel).value,
    format,
  });
  if (!result.ok) {
    problem.textContent = result.error.message;
    problem.hidden = false;
    return;
  }
  detours.set(lesson.concept_id, result.data.detour);
  showChat(lesson);
  updateComposer();
  chat.lastElementChild?.scrollIntoView({ block: "nearest", behavior: "smooth" });
}
