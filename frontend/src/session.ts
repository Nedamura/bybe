// A teaching session (step 7.7, screen briefs 5 and 6): the plan, then the teaching frame with
// the Teach Lino chat, then finishing (Lino's seatwork).
//
// Each message the student sends is POST /api/sessions/<id>/lessons. The first message about a
// concept is the explanation; later ones are replies in the same conversation, which Lino hears
// together with the earlier turns (DEC-033 item 4). The session's messages come from
// GET /api/sessions/<id>, so an unfinished session continues where the student left off.

import { get, post, type ApiError } from "./api.js";
import { splitReply } from "./chat_text.js";
import { el, fill, lino, staticUrl } from "./dom.js";
import { required } from "./forms.js";
import { showXpMoment } from "./moments.js";
import { termCard, type TermCard } from "./term_card.js";
import type { AnalogyNeeds, AnalogyPair, FollowUp, JargonNeeds, KnowledgeCheck, LessonMessage, PlannedLesson, TeachingSession, TopicState } from "./types.js";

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
const conversationDone = required<HTMLElement>("[data-conversation-done]", root);
const gotIt = required<HTMLElement>("[data-got-it]", root);
const gotItText = required<HTMLElement>("[data-got-it-text]", root);
const teachAreas = root.querySelectorAll<HTMLElement>("[data-teach-area]");
// Finishing
const finishAsk = required<HTMLElement>("[data-finish-ask]", root);

let plan: PlannedLesson[] = [];
let index = 0;
// concept id -> messages, oldest first: the Teach Lino conversation and any follow-up's messages
const conversations = new Map<number, LessonMessage[]>();
const drafts = new Map<number, string>(); // concept id -> what the student was typing
// concept id -> the follow-up Lino offers for it now (DEC-042), as the server chose it
const followUps = new Map<number, FollowUp | null>();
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
  for (const [concept, followUp] of Object.entries(result.data.follow_ups ?? {})) {
    followUps.set(Number(concept), followUp);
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

/** The Teach Lino messages about a concept (a follow-up's messages left out): they set the
 * topic guide, "Lino gets it", and the message limit. */
function teachMessages(lesson: PlannedLesson): LessonMessage[] {
  return messagesAbout(lesson).filter((message) => message.lesson_type === "feynman");
}

function jargonMessages(lesson: PlannedLesson): LessonMessage[] {
  return messagesAbout(lesson).filter((message) => message.lesson_type === "jargon");
}

function current(): PlannedLesson {
  const lesson = plan[index];
  if (lesson === undefined) throw new Error("No lesson at this place in the plan");
  return lesson;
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
  lessonCount.textContent = `Lesson ${index + 1} of ${plan.length}`;
  lessonBar.style.width = `${Math.round(((index + 1) / plan.length) * 100)}%`;
  lessonMeta.textContent = `${lesson.module_title} · ${lessonKind(lesson)}`;
  conceptTitle.textContent = lesson.concept_title;
  nextButton.hidden = index >= plan.length - 1;
  finishAsk.hidden = true;
  lessonProblem.hidden = true;
  nap.hidden = true;
  messageProblem.hidden = true;
  messageBox.value = drafts.get(lesson.concept_id) ?? "";
  showTeachArea();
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
  const { recap, question } = splitReply(text);
  return el("li", { class: "chat__entry chat__entry--lino" },
    el("span", { class: "chat__who", text: lino() }),
    el("p", { class: "chat__text" },
      recap ? el("span", { class: question ? "chat__recap" : "", text: recap }) : null,
      question ? el("span", { class: "chat__question", text: question }) : null));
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

function showChat(lesson: PlannedLesson): void {
  const messages = messagesAbout(lesson);
  // Lino opens with his line for this lesson, such as "Ooh, Primary keys! Can you teach me that one?"
  const entries: HTMLLIElement[] = [linoBubble(lesson.lino_line)];
  let jargonShown = false;
  for (const message of messages) {
    if (message.lesson_type !== "feynman" && !jargonShown) {
      // A follow-up's messages follow a small heading with its word or analogy (DEC-042)
      jargonShown = true;
      const heading = message.lesson_type === "analogy"
        ? `Analogy Craft · ${(message.needs as unknown as AnalogyNeeds).analogy}`
        : `Jargon Buster · ${(message.needs as unknown as JargonNeeds).term}`;
      entries.push(el("li", { class: "chat__divider", text: heading }));
    }
    entries.push(studentBubble(message.explanation), linoBubble(message.lino_reaction));
    const needs = message.needs as unknown as JargonNeeds;
    if (message.lesson_type === "jargon" && needs.understood) {
      entries.push(el("li", { class: "chat__understood" }, understoodCard(needs)));
    }
    const analogy = message.needs as unknown as AnalogyNeeds;
    if (message.lesson_type === "analogy" && analogy.done && analogy.pairs.length > 0) {
      entries.push(el("li", { class: "chat__pairs" }, pairList(analogy.pairs)));
    }
  }
  // An offer Lino made that the student hasn't answered yet stays at the end
  const offer = followUps.get(lesson.concept_id);
  if (offer && offerState(lesson) === "offered") entries.push(offerBubble(lesson, offer, null));
  fill(chat, ...entries);
  setLino(messages.length > 0 ? "happy" : "curious");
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
}

// ------------------------------------------------------------------ the message box

function countWords(text: string): number {
  const trimmed = text.trim();
  return trimmed === "" ? 0 : trimmed.split(/\s+/).length;
}

function minimumNow(): number {
  return messagesAbout(current()).length > 0 ? REPLY_MIN_WORDS : MIN_WORDS;
}

/** True when Lino said he gets the concept after the latest Teach Lino message about it. The
 * server decides this (all topics explained, no wrong idea); the page only shows it. */
function linoGetsIt(lesson: PlannedLesson): boolean {
  return teachMessages(lesson).at(-1)?.needs.lino_gets_it === true;
}

function updateComposer(): void {
  const sent = teachMessages(current()).length;
  const left = MAX_MESSAGES - sent;
  const getsIt = linoGetsIt(current());
  const lastConcept = index >= plan.length - 1;
  composer.hidden = left <= 0;
  conversationDone.hidden = left > 0 || getsIt;
  // When Lino gets it, the conversation can end: point to the next step, but let the student
  // add more if they want (nothing is locked)
  gotIt.hidden = !getsIt;
  gotItText.textContent =
    (lastConcept ? "Finish the session whenever you're ready." : "Move on to the next concept whenever you're ready.") +
    (left > 0 ? " You can still add more below." : "");
  nextButton.classList.toggle("button--ready", getsIt && !lastConcept);
  finishButton.classList.toggle("button--ready", getsIt && lastConcept);
  composerLabel.textContent = sent === 0 ? `Explain it to ${lino()}` : getsIt ? "Add more (optional)" : `Answer ${lino()}`;
  messageBox.placeholder =
    sent === 0 ? "Explain it in your own words…" : getsIt ? "Anything else to add?" : "Write your answer…";
  sendButton.textContent = sent === 0 ? `Send to ${lino()}` : "Send reply";
  updateWordCount();
}

function updateWordCount(): void {
  const words = countWords(messageBox.value);
  const minimum = minimumNow();
  const sent = teachMessages(current()).length;
  const left = MAX_MESSAGES - sent;
  // Counters only when they help (DEC-037 item 6): while the text is too short or too long, and
  // on the last reply. The limit never reads like a quota to fill
  const counted = `${words} ${words === 1 ? "word" : "words"}`;
  const parts = [
    words === 0 && sent === 0 ? `At least ${minimum} words` : "", // a hint for the first message only
    words > 0 && words < minimum ? `${counted} · at least ${minimum}` : "",
    words > MAX_WORDS ? `${counted} · at most ${MAX_WORDS}` : "",
    sent > 0 && left === 1 ? "Last reply" : "",
  ].filter(Boolean);
  wordCount.textContent = parts.join(" · ");
  sendButton.disabled = sending || words < minimum || words > MAX_WORDS;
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
  const lesson = current();
  const text = messageBox.value;
  sending = true;
  messageBox.disabled = true;
  updateWordCount();
  messageProblem.hidden = true;
  nap.hidden = true;

  // Show the message at once, with Lino thinking under it
  const mine = studentBubble(text.trim());
  const thinking = thinkingBubble();
  chat.append(mine, thinking);
  setLino("thinking");
  thinking.scrollIntoView({ block: "nearest", behavior: "smooth" });

  const result = await post<LessonMessage>(`/api/sessions/${sessionId}/lessons`, {
    concept_id: lesson.concept_id,
    explanation: text,
  });

  sending = false;
  messageBox.disabled = false;
  if (!result.ok) {
    mine.remove();
    thinking.remove();
    showSendProblem(result.error);
    updateWordCount();
    return;
  }

  const message = result.data;
  conversations.set(lesson.concept_id, [...messagesAbout(lesson), message]);
  // The server saved the tidied text; show that, then Lino's reply
  mine.replaceWith(studentBubble(message.explanation));
  thinking.replaceWith(linoBubble(message.lino_reaction));
  setLino("happy");
  messageBox.value = "";
  drafts.delete(lesson.concept_id);
  showTopics(lesson);
  updateComposer();
  if (!composer.hidden) messageBox.focus();
  followUps.set(lesson.concept_id, message.follow_up ?? null);
  const repliesLeft = MAX_MESSAGES - teachMessages(lesson).length;
  if (linoGetsIt(lesson) || repliesLeft <= 0) {
    // The conversation has ended: Lino may offer his follow-up (DEC-042 item 3)
    offerIfPending(lesson, null);
    void celebrate(lesson);
  }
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
  if (error.code === "OFF_TOPIC" || error.code === "NOT_ENGLISH") setLino("confused");
  messageProblem.textContent = error.message; // every refusal is a friendly sentence
  messageProblem.hidden = false;
  messageBox.focus();
}

// ------------------------------------------------------------------ next and finish

nextButton.addEventListener("click", () => {
  if (index >= plan.length - 1) return;
  // Moving on ends the conversation: Lino offers his follow-up first, once (DEC-042 item 3)
  if (offerIfPending(current(), "next")) return;
  goToNext();
});

function goToNext(): void {
  if (index >= plan.length - 1) return;
  const leaving = current();
  showLesson(index + 1);
  void celebrate(leaving);
}

// ------------------------------------------------------------------ Lino's follow-up (DEC-042)

type OfferState = "offered" | "declined";
const BUILT_FOLLOW_UPS: FollowUp["kind"][] = ["jargon", "analogy"];

/** Open the follow-up Lino offered (or one already started) for a concept. */
function openFollowUp(lesson: PlannedLesson): void {
  const kind = followUps.get(lesson.concept_id)?.kind ?? messagesAbout(lesson).find((m) => m.lesson_type !== "feynman")?.lesson_type;
  if (kind === "analogy") openAnalogy(lesson);
  else openJargon(lesson);
}
const OFFERS_KEY = `bybe.follow-ups.${sessionId}`;

/** What happened to Lino's offer for a concept in this session, kept in the tab's storage. */
function offerStates(): Record<string, OfferState> {
  try {
    const saved: unknown = JSON.parse(sessionStorage.getItem(OFFERS_KEY) ?? "{}");
    return saved && typeof saved === "object" ? (saved as Record<string, OfferState>) : {};
  } catch {
    return {};
  }
}

function offerState(lesson: PlannedLesson): OfferState | undefined {
  return offerStates()[String(lesson.concept_id)];
}

function saveOfferState(lesson: PlannedLesson, state: OfferState): void {
  try {
    sessionStorage.setItem(OFFERS_KEY, JSON.stringify({ ...offerStates(), [lesson.concept_id]: state }));
  } catch {
    // Storage can be blocked; Lino may then offer again after a reload
  }
}

/** Lino offers his follow-up in the chat if he has one he hasn't offered yet. `then` is what the
 * student was doing ("next", "finish", or null when the conversation ended by itself), which the
 * second button then does. Returns true if he offered. Only built types reach the page. */
function offerIfPending(lesson: PlannedLesson, then: "next" | "finish" | null): boolean {
  const offer = followUps.get(lesson.concept_id);
  if (!offer || !BUILT_FOLLOW_UPS.includes(offer.kind) || offerState(lesson) !== undefined) return false;
  saveOfferState(lesson, "offered");
  const bubble = offerBubble(lesson, offer, then);
  chat.append(bubble);
  setLino("curious");
  bubble.scrollIntoView({ block: "nearest", behavior: "smooth" });
  return true;
}

/** Lino's offer: his line, with "Let's do it" and a way to carry on without it. */
function offerBubble(lesson: PlannedLesson, offer: FollowUp, then: "next" | "finish" | null): HTMLLIElement {
  const accept = el("button", { class: "button button--small", text: "Let's do it", attrs: { type: "button" } });
  const laterText = then === "next" ? "Next concept →" : then === "finish" ? "Finish session" : "Not now";
  const later = el("button", { class: "button button--small button--secondary", text: laterText, attrs: { type: "button" } });
  const bubble = el("li", { class: "chat__entry chat__entry--lino chat__entry--offer" },
    el("span", { class: "chat__who", text: lino() }),
    el("div", {},
      el("p", { class: "chat__text" }, el("span", { class: "chat__question", text: offer.line })),
      el("div", { class: "chat__choices" }, accept, later)));
  accept.addEventListener("click", () => openFollowUp(lesson));
  later.addEventListener("click", () => {
    saveOfferState(lesson, "declined");
    bubble.querySelector(".chat__choices")?.remove();
    if (then === "next") goToNext();
    else if (then === "finish") askToFinish();
  });
  return bubble;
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

finishButton.addEventListener("click", () => {
  if (offerIfPending(current(), "finish")) return;
  askToFinish();
});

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

// ------------------------------------------------------------------ Jargon Buster (DEC-042)
// Lino holds up the word he didn't understand; the student explains it in a sentence or two.
// The server chose the word and checks the explanation; the card cracks while Lino reads it and
// splits when he gets it, with "What Lino understood" under it (Figma "Session · Jargon Buster").

const jargonArea = required<HTMLElement>("[data-jargon]", root);
const jargonLino = required<HTMLImageElement>("[data-jargon-lino]", root);
const jargonCardSlot = required<HTMLElement>("[data-jargon-card]", root);
const jargonExchange = required<HTMLOListElement>("[data-jargon-exchange]", root);
const jargonUnderstood = required<HTMLElement>("[data-jargon-understood]", root);
const jargonForm = required<HTMLFormElement>("[data-jargon-form]", root);
const jargonAsk = required<HTMLElement>("[data-jargon-ask]", root);
const jargonBox = required<HTMLTextAreaElement>("[data-jargon-message]", root);
const jargonProblem = required<HTMLElement>("[data-jargon-problem]", root);
const jargonCount = required<HTMLElement>("[data-jargon-count]", root);
const jargonSend = required<HTMLButtonElement>("[data-jargon-send]", root);
const jargonDone = required<HTMLElement>("[data-jargon-done]", root);
let card: TermCard | null = null;

/** Back to the Teach Lino chat (showLesson then fills it). */
function showTeachArea(): void {
  jargonArea.hidden = true;
  analogyArea.hidden = true;
  for (const area of teachAreas) area.hidden = false;
  linoImage.hidden = false;
}

function setJargonLino(mood: "curious" | "happy" | "thinking" | "sleepy" | "confused"): void {
  jargonLino.src = staticUrl(`lino/${mood}.svg`);
}

function capitalised(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/** The "What Lino understood" card (Figma): Lino, the word, and his one-sentence meaning. */
function understoodCard(needs: JargonNeeds): HTMLElement {
  return el("div", { class: "understood" },
    el("span", { class: "understood__lino", attrs: { "aria-hidden": "true" } },
      el("img", { attrs: { src: staticUrl("lino/happy.svg"), width: "119", height: "161", alt: "" } })),
    el("div", { class: "understood__text" },
      el("p", { class: "understood__label", text: `What ${lino()} understood` }),
      el("p", { class: "understood__term", text: capitalised(needs.term) }),
      el("p", { class: "understood__meaning", text: needs.what_lino_understood })));
}

function bustedMessage(lesson: PlannedLesson): LessonMessage | undefined {
  return jargonMessages(lesson).find((message) => (message.needs as unknown as JargonNeeds).understood);
}

function openJargon(lesson: PlannedLesson): void {
  const tried = jargonMessages(lesson);
  const offer = followUps.get(lesson.concept_id);
  const term = offer?.term ?? (tried[0]?.needs as unknown as JargonNeeds | undefined)?.term;
  if (!term) return;
  saveDraft();
  for (const area of teachAreas) area.hidden = true;
  analogyArea.hidden = true;
  nap.hidden = true;
  topicGuide.hidden = true;
  linoImage.hidden = true;
  jargonArea.hidden = false;
  jargonProblem.hidden = true;

  card = termCard(term);
  fill(jargonCardSlot, card.element);
  card.layout(); // now that it is on the page, with its font
  const busted = bustedMessage(lesson);
  card.setState(busted ? "busted" : tried.length > 0 ? "cracked" : "whole", false);
  fill(jargonExchange, ...tried.flatMap((message) => [studentBubble(message.explanation), linoBubble(message.lino_reaction)]));
  fill(jargonUnderstood, busted ? understoodCard(busted.needs as unknown as JargonNeeds) : null);
  setJargonLino(busted ? "happy" : "curious");
  updateJargonForm(lesson);
  conceptTitle.scrollIntoView({ block: "start", behavior: "smooth" });
  if (!jargonForm.hidden) jargonBox.focus({ preventScroll: true });
}

function updateJargonForm(lesson: PlannedLesson): void {
  const tried = jargonMessages(lesson).length;
  const busted = bustedMessage(lesson) !== undefined;
  const canTry = !busted && followUps.get(lesson.concept_id)?.kind === "jargon";
  jargonForm.hidden = !canTry;
  jargonAsk.textContent = tried > 0 ? `Try explaining it to ${lino()} another way.` : `Explain it to ${lino()} in a sentence or two.`;
  jargonDone.hidden = busted || canTry;
  jargonDone.textContent = `${lino()} will keep wondering about that word for now. Let's move on!`;
  const lastConcept = index >= plan.length - 1;
  nextButton.classList.toggle("button--ready", busted && !lastConcept);
  finishButton.classList.toggle("button--ready", busted && lastConcept);
  updateJargonCount();
}

function updateJargonCount(): void {
  const words = countWords(jargonBox.value);
  const counted = `${words} ${words === 1 ? "word" : "words"}`;
  jargonCount.textContent =
    words > 0 && words < REPLY_MIN_WORDS ? `${counted} · at least ${REPLY_MIN_WORDS}`
      : words > JARGON_MAX_WORDS ? `${counted} · at most ${JARGON_MAX_WORDS}`
        : "";
  jargonSend.disabled = sending || words < REPLY_MIN_WORDS || words > JARGON_MAX_WORDS;
}

jargonBox.addEventListener("input", () => {
  jargonProblem.hidden = true;
  updateJargonCount();
});

jargonBox.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    jargonForm.requestSubmit();
  }
});

jargonForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!jargonSend.disabled) void sendJargon();
});

required<HTMLButtonElement>("[data-jargon-back]", root).addEventListener("click", () => showLesson(index));

async function sendJargon(): Promise<void> {
  const lesson = current();
  const text = jargonBox.value;
  const before = card?.element.dataset.state === "cracked" ? "cracked" : "whole";
  sending = true;
  jargonBox.disabled = true;
  updateJargonCount();
  jargonProblem.hidden = true;
  nap.hidden = true;

  // The explanation shows at once; the card cracks while Lino reads it
  const mine = studentBubble(text.trim());
  const thinking = thinkingBubble();
  jargonExchange.append(mine, thinking);
  card?.setState("cracked");
  setJargonLino("thinking");
  thinking.scrollIntoView({ block: "nearest", behavior: "smooth" });

  const result = await post<LessonMessage>(`/api/sessions/${sessionId}/lessons`, {
    concept_id: lesson.concept_id,
    lesson_type: "jargon",
    explanation: text,
  });

  sending = false;
  jargonBox.disabled = false;
  if (!result.ok) {
    mine.remove();
    thinking.remove();
    card?.setState(before, false);
    showJargonProblem(result.error);
    updateJargonCount();
    return;
  }

  const message = result.data;
  conversations.set(lesson.concept_id, [...messagesAbout(lesson), message]);
  followUps.set(lesson.concept_id, message.follow_up ?? null);
  mine.replaceWith(studentBubble(message.explanation));
  thinking.replaceWith(linoBubble(message.lino_reaction));
  jargonBox.value = "";
  const needs = message.needs as unknown as JargonNeeds;
  if (needs.understood) {
    card?.setState("busted"); // the card splits
    setJargonLino("happy");
    fill(jargonUnderstood, understoodCard(needs));
  } else {
    setJargonLino("confused");
  }
  updateJargonForm(lesson);
  if (!jargonForm.hidden) jargonBox.focus();
}

function showJargonProblem(error: ApiError): void {
  if (error.code === "LINO_UNAVAILABLE") {
    nap.hidden = false; // the explanation stays in the box, so the student can send it again
    setJargonLino("sleepy");
    return;
  }
  setJargonLino("curious");
  jargonProblem.textContent = error.message; // every refusal is a friendly sentence
  jargonProblem.hidden = false;
  if (error.code === "NO_FOLLOW_UP") {
    followUps.set(current().concept_id, null);
    updateJargonForm(current());
  }
  jargonBox.focus();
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

// ------------------------------------------------------------------ Analogy Craft (DEC-042)
// When Lino wants more clarification, the student compares the concept with something familiar:
// its name on the ticket ("Student ID") and how the two work the same way. Lino lines up the
// matching parts on the ticket, and asks one clarification only when part of it is vague or
// misleading (Figma "Session · Analogy Craft").

const ANALOGY_MAX_WORDS = Number(root.dataset.analogyMaxWords);
const analogyArea = required<HTMLElement>("[data-analogy]", root);
const analogyLino = required<HTMLImageElement>("[data-analogy-lino]", root);
const analogyBubble = required<HTMLElement>("[data-analogy-bubble]", root);
const analogyTicket = required<HTMLElement>("[data-analogy-ticket]", root);
const ticketStock = required<SVGSVGElement>("[data-ticket-stock]", root);
const analogyConcept = required<HTMLElement>("[data-analogy-concept]", root);
const analogyName = required<HTMLInputElement>("[data-analogy-name]", root);
const analogyPairs = required<HTMLElement>("[data-analogy-pairs]", root);
const analogyPairList = required<HTMLUListElement>("[data-analogy-pair-list]", root);
const analogyExchange = required<HTMLOListElement>("[data-analogy-exchange]", root);
const analogyForm = required<HTMLFormElement>("[data-analogy-form]", root);
const analogyAsk = required<HTMLElement>("[data-analogy-ask]", root);
const analogyBox = required<HTMLTextAreaElement>("[data-analogy-message]", root);
const analogyProblem = required<HTMLElement>("[data-analogy-problem]", root);
const analogyCount = required<HTMLElement>("[data-analogy-count]", root);
const analogySend = required<HTMLButtonElement>("[data-analogy-send]", root);

function analogyMessages(lesson: PlannedLesson): LessonMessage[] {
  return messagesAbout(lesson).filter((message) => message.lesson_type === "analogy");
}

function setAnalogyLino(mood: "curious" | "happy" | "thinking" | "sleepy" | "confused"): void {
  analogyLino.src = staticUrl(`lino/${mood}.svg`);
}

/** "Primary keys" -> "primary keys" (an acronym such as "SQL joins" stays as it is). */
function inSentence(title: string): string {
  return /^[A-Z][a-z]/.test(title) ? title.charAt(0).toLowerCase() + title.slice(1) : title;
}

/** The matched parts, one row each: the concept's part ⇄ the analogy's part (Figma). */
function pairList(pairs: AnalogyPair[]): HTMLUListElement {
  return el("ul", { class: "ticket__pair-list" }, ...pairs.map((pair) => pairRow(pair)));
}

function pairRow(pair: AnalogyPair): HTMLLIElement {
  return el("li", { class: "ticket__pair" },
    el("span", { text: pair.concept_part }),
    el("img", { class: "ticket__pair-arrows", attrs: { src: staticUrl("analogy/pair-arrows.svg"), width: "17", height: "17", alt: "works like" } }),
    el("span", { text: pair.analogy_part }));
}

function openAnalogy(lesson: PlannedLesson): void {
  saveDraft();
  for (const area of teachAreas) area.hidden = true;
  jargonArea.hidden = true;
  nap.hidden = true;
  topicGuide.hidden = true;
  linoImage.hidden = true;
  analogyArea.hidden = false;
  analogyProblem.hidden = true;

  const tried = analogyMessages(lesson);
  analogyBubble.textContent = `What's something familiar that works like ${inSentence(lesson.concept_title)}?`;
  analogyConcept.textContent = lesson.concept_title;
  const first = tried[0]?.needs as unknown as AnalogyNeeds | undefined;
  analogyName.value = first ? first.analogy : analogyName.value;
  analogyName.readOnly = first !== undefined; // the name is kept from the first message
  analogyName.classList.toggle("ticket__name--set", first !== undefined);
  fill(analogyExchange, ...tried.flatMap((message) => [studentBubble(message.explanation), linoBubble(message.lino_reaction)]));
  showPairs(lesson);
  updateAnalogyForm(lesson);
  const done = tried.some((message) => (message.needs as unknown as AnalogyNeeds).done);
  setAnalogyLino(done ? "happy" : "curious");
  drawTicket();
  conceptTitle.scrollIntoView({ block: "start", behavior: "smooth" });
  if (!analogyForm.hidden) (analogyName.readOnly ? analogyBox : analogyName).focus({ preventScroll: true });
}

/** The latest matched parts (the answer to a clarification lines up the whole analogy again). */
function showPairs(lesson: PlannedLesson): void {
  const withPairs = analogyMessages(lesson)
    .map((message) => (message.needs as unknown as AnalogyNeeds).pairs)
    .filter((pairs) => pairs.length > 0);
  const pairs = withPairs.at(-1) ?? [];
  analogyPairs.hidden = pairs.length === 0;
  fill(analogyPairList, ...pairs.map((pair) => pairRow(pair)));
  drawTicket();
}

function updateAnalogyForm(lesson: PlannedLesson): void {
  const tried = analogyMessages(lesson);
  const done = tried.some((message) => (message.needs as unknown as AnalogyNeeds).done);
  const canSend = !done && followUps.get(lesson.concept_id)?.kind === "analogy";
  analogyForm.hidden = !canSend;
  analogyAsk.textContent = tried.length > 0 ? `Answer ${lino()}` : "How do they work the same way?";
  analogyBox.placeholder = tried.length > 0 ? "Write your answer…" : "Describe what the two have in common…";
  const lastConcept = index >= plan.length - 1;
  nextButton.classList.toggle("button--ready", done && !lastConcept);
  finishButton.classList.toggle("button--ready", done && lastConcept);
  updateAnalogyCount();
}

function updateAnalogyCount(): void {
  const words = countWords(analogyBox.value);
  const counted = `${words} ${words === 1 ? "word" : "words"}`;
  analogyCount.textContent =
    words > 0 && words < REPLY_MIN_WORDS ? `${counted} · at least ${REPLY_MIN_WORDS}`
      : words > ANALOGY_MAX_WORDS ? `${counted} · at most ${ANALOGY_MAX_WORDS}`
        : "";
  const named = analogyName.value.trim() !== "";
  analogySend.disabled = sending || !named || words < REPLY_MIN_WORDS || words > ANALOGY_MAX_WORDS;
}

analogyName.addEventListener("input", () => {
  analogyProblem.hidden = true;
  analogyName.classList.toggle("ticket__name--set", analogyName.value.trim() !== "");
  updateAnalogyCount();
});
analogyBox.addEventListener("input", () => {
  analogyProblem.hidden = true;
  updateAnalogyCount();
});
analogyBox.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    analogyForm.requestSubmit();
  }
});
analogyForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!analogySend.disabled) void sendAnalogy();
});
required<HTMLButtonElement>("[data-analogy-back]", root).addEventListener("click", () => showLesson(index));

async function sendAnalogy(): Promise<void> {
  const lesson = current();
  const text = analogyBox.value;
  sending = true;
  analogyBox.disabled = true;
  updateAnalogyCount();
  analogyProblem.hidden = true;
  nap.hidden = true;

  const mine = studentBubble(text.trim());
  const thinking = thinkingBubble();
  analogyExchange.append(mine, thinking);
  setAnalogyLino("thinking");
  thinking.scrollIntoView({ block: "nearest", behavior: "smooth" });

  const result = await post<LessonMessage>(`/api/sessions/${sessionId}/lessons`, {
    concept_id: lesson.concept_id,
    lesson_type: "analogy",
    analogy: analogyName.value,
    explanation: text,
  });

  sending = false;
  analogyBox.disabled = false;
  if (!result.ok) {
    mine.remove();
    thinking.remove();
    if (result.error.code === "LINO_UNAVAILABLE") {
      nap.hidden = false;
      setAnalogyLino("sleepy");
    } else {
      setAnalogyLino("confused");
      analogyProblem.textContent = result.error.message;
      analogyProblem.hidden = false;
    }
    updateAnalogyCount();
    return;
  }

  const message = result.data;
  conversations.set(lesson.concept_id, [...messagesAbout(lesson), message]);
  followUps.set(lesson.concept_id, message.follow_up ?? null);
  mine.replaceWith(studentBubble(message.explanation));
  thinking.replaceWith(linoBubble(message.lino_reaction));
  analogyBox.value = "";
  const needs = message.needs as unknown as AnalogyNeeds;
  analogyName.value = needs.analogy;
  analogyName.readOnly = true;
  analogyName.classList.add("ticket__name--set");
  showPairs(lesson);
  setAnalogyLino(needs.done ? "happy" : "curious");
  updateAnalogyForm(lesson);
  if (!analogyForm.hidden) analogyBox.focus();
}

// ---- The ticket stock, drawn to the ticket's size (Figma's cut-edge ticket: notched corners,
// scalloped sides, a hard ink shadow, and a red inner outline), so it grows with the matched parts

function ticketPath(x0: number, y0: number, x1: number, y1: number, r: number, bump: number): string {
  const c = (r * 2) / 3;
  const parts = [`M${x0 + r} ${y0}H${x1 - r}`, `C${x1 - r} ${y0 + c} ${x1 - c} ${y0 + r} ${x1} ${y0 + r}`];
  let y = y0 + r + 6.5;
  parts.push(`V${y}`);
  while (y + 10 <= y1 - r) {
    parts.push(`C${x1 - bump} ${y + 2} ${x1 - bump} ${y + 4} ${x1} ${y + 6}V${y + 10}`);
    y += 10;
  }
  parts.push(`V${y1 - r}`, `C${x1 - c} ${y1 - r} ${x1 - r} ${y1 - c} ${x1 - r} ${y1}`, `H${x0 + r}`);
  parts.push(`C${x0 + r} ${y1 - c} ${x0 + c} ${y1 - r} ${x0} ${y1 - r}`);
  y = y1 - r - 6.5;
  parts.push(`V${y}`);
  while (y - 10 >= y0 + r) {
    parts.push(`C${x0 + bump} ${y - 2} ${x0 + bump} ${y - 4} ${x0} ${y - 6}V${y - 10}`);
    y -= 10;
  }
  parts.push(`V${y0 + r}`, `C${x0 + c} ${y0 + r} ${x0 + r} ${y0 + c} ${x0 + r} ${y0}Z`);
  return parts.join("");
}

function drawTicket(): void {
  const width = analogyTicket.clientWidth;
  const height = analogyTicket.clientHeight;
  if (width === 0 || height === 0) return;
  const svgNs = "http://www.w3.org/2000/svg";
  const path = (d: string, attrs: Record<string, string>) => {
    const element = document.createElementNS(svgNs, "path");
    element.setAttribute("d", d);
    for (const [name, value] of Object.entries(attrs)) element.setAttribute(name, value);
    return element;
  };
  ticketStock.setAttribute("viewBox", `0 0 ${width} ${height}`);
  ticketStock.setAttribute("width", String(width));
  ticketStock.setAttribute("height", String(height));
  ticketStock.replaceChildren(
    path(ticketPath(2, 6, width - 2, height - 2, 23, 5.33), { class: "ticket__shadow" }),
    path(ticketPath(2, 2, width - 2, height - 6, 23, 5.33), { class: "ticket__face" }),
    path(ticketPath(15, 14, width - 15, height - 18, 22, 5.17), { class: "ticket__outline" }),
  );
}

new ResizeObserver(() => {
  if (!analogyArea.hidden) drawTicket();
}).observe(analogyTicket);
