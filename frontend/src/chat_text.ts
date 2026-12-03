// Splitting Lino's chat reply into what he repeats back and the question he asks, so the chat
// can show them differently. Lino's reply is one piece of text (Gemini writes it that way), so it
// is split here by sentences: his LAST question is the question; everything before it is what he
// took in (often itself a question, "So the switch uses MAC addresses?"), and anything after it
// is a short aside (DEC-044 item 6: before, everything from his first "?" was highlighted).

export interface ReplyParts {
  recap: string; // what Lino says back in his own words, before his question ("" if he only asks)
  question: string; // his last question ("" if he asks nothing)
  after: string; // anything after that question ("" usually)
}

/** A sentence: text up to ".", "!" or "?" (with any closing quote or bracket), plus the spaces
 * after it. The last piece may have no end mark. */
const SENTENCE = /[^.!?]*(?:[.!?]+["”’')]*|$)\s*/g;

/** A sentence that asks something: it ends in "?", maybe followed by a closing quote. */
const ASKS = /\?["”’')]*\s*$/;

export function splitReply(text: string): ReplyParts {
  const sentences = (text.match(SENTENCE) ?? []).filter((sentence) => sentence !== "");
  const asking = sentences.map((sentence, place) => (ASKS.test(sentence) ? place : -1)).filter((place) => place >= 0);
  const last = asking.at(-1);
  if (last === undefined) return { recap: text, question: "", after: "" };
  return {
    recap: sentences.slice(0, last).join("").trimEnd(),
    question: (sentences[last] ?? "").trim(),
    after: sentences.slice(last + 1).join("").trim(),
  };
}

/** The last question in Lino's reply ("" if he asks nothing): what he waits for an answer to. */
export function lastQuestion(text: string): string {
  return splitReply(text).question;
}
