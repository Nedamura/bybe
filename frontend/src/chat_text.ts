// Splitting Lino's chat reply into what he repeats back and the question he asks, so the chat
// can show them differently. Lino's reply is one piece of text (Gemini writes it that way), so it
// is split here by sentences: everything from the first sentence that ends in "?" is the question.

export interface ReplyParts {
  recap: string; // what Lino says back in his own words ("" if he only asks)
  question: string; // his question and anything after it ("" if he asks nothing)
}

/** A sentence: text up to ".", "!" or "?" (with any closing quote or bracket), plus the spaces
 * after it. The last piece may have no end mark. */
const SENTENCE = /[^.!?]*(?:[.!?]+["”’')]*|$)\s*/g;

/** A sentence that asks something: it ends in "?", maybe followed by a closing quote. */
const ASKS = /\?["”’')]*\s*$/;

export function splitReply(text: string): ReplyParts {
  const sentences = (text.match(SENTENCE) ?? []).filter((sentence) => sentence !== "");
  const first = sentences.findIndex((sentence) => ASKS.test(sentence));
  if (first === -1) return { recap: text, question: "" };
  return {
    recap: sentences.slice(0, first).join("").trimEnd(),
    question: sentences.slice(first).join("").trim(),
  };
}

/** The last question in Lino's reply ("" if he asks nothing): what he waits for an answer to. */
export function lastQuestion(text: string): string {
  const sentences = (text.match(SENTENCE) ?? []).filter((sentence) => sentence !== "");
  const asking = sentences.filter((sentence) => ASKS.test(sentence));
  return (asking.at(-1) ?? "").trim();
}
