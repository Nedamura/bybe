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
import type { LessonMessage, PlannedLesson, TeachingSession, TopicState } from "./types.js";

const root = required<HTMLElement>("[data-session]");
const sessionId = Number(root.dataset.sessionId);
const MIN_WORDS = Number(root.dataset.minWords);
const REPLY_MIN_WORDS = Number(root.dataset.replyMinWords);
const MAX_WORDS = Number(root.dataset.maxWords);
const MAX_MESSAGES = Number(root.dataset.maxMessages);
// Teaching XP (DEC-029): this much per concept taught, for the first few concepts of a session
const XP_PER_LESSON = Number(root.dataset.xpPerLesson);
const XP_LESSONS_COUNTED = Number(root.dataset.xpLessonsCounted);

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
// Finishing
const finishAsk = required<HTMLElement>("[data-finish-ask]", root);

let plan: PlannedLesson[] = [];
let index = 0;
const conversations = new Map<number, LessonMessage[]>(); // concept id -> messages, oldest first
const drafts = new Map<number, string>(); // concept id -> what the student was typing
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
  begin.disabled = false;
  begin.addEventListener("click", () => {
    // Continue at the last concept taught, or start at the first
    const taught = plan.map((lesson, position) => (messagesAbout(lesson).length > 0 ? position : -1));
    showStage("teach");
    showLesson(Math.max(0, ...taught));
  });
}

function showStage(stage: "plan" | "teach" | "finishing"): void {
  for (const section of root.querySelectorAll<HTMLElement>("[data-stage]")) {
    section.hidden = section.dataset.stage !== stage;
  }
  window.scrollTo({ top: 0 });
}

function messagesAbout(lesson: PlannedLesson): LessonMessage[] {
  return conversations.get(lesson.concept_id) ?? [];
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
  const entries = [linoBubble(lesson.lino_line)];
  for (const message of messages) {
    entries.push(studentBubble(message.explanation), linoBubble(message.lino_reaction));
  }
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
  const states = messagesAbout(lesson).at(-1)?.needs.topics ?? {};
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

/** True when Lino said he gets the concept after the latest message about it. The server
 * decides this (all topics explained, no wrong idea); the page only shows it. */
function linoGetsIt(lesson: PlannedLesson): boolean {
  return messagesAbout(lesson).at(-1)?.needs.lino_gets_it === true;
}

function updateComposer(): void {
  const sent = messagesAbout(current()).length;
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
  const sent = messagesAbout(current()).length;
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
  const repliesLeft = MAX_MESSAGES - messagesAbout(lesson).length;
  if (linoGetsIt(lesson) || repliesLeft <= 0) void celebrate(lesson);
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
  const leaving = current();
  showLesson(index + 1);
  void celebrate(leaving);
});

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
});

required<HTMLButtonElement>("[data-finish-cancel]", root).addEventListener("click", () => {
  finishAsk.hidden = true;
});

required<HTMLButtonElement>("[data-finish-confirm]", root).addEventListener("click", () => void finish());

async function finish(): Promise<void> {
  saveDraft();
  showStage("finishing");
  const result = await post<TeachingSession>(`/api/sessions/${sessionId}/finish`);
  if (result.ok) {
    window.location.reload(); // the finished session's page shows the results (step 7.8)
    return;
  }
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
