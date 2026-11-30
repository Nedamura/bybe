# Bybe — Screen Brief for Phase 7 Wireframes

**For:** whoever designs Bybe's screens (the project owner, ChatGPT, or Figma's AI).
**Written:** 2026-11-29, from the finished backend (Phases 0–5).
**Status:** a design brief, not an approved decision. The screens are settled at `PROPOSE: Phase 7`.

## How to use this brief

- **Every screen below is something the backend already does.** Design how it looks and feels; keep what it shows and what the student can do.
- **"Required" means the backend needs it, or the project owner asked for it.** "Your call" means the design decides.
- **Use sample data only:** made-up usernames, modules, and notes, never real people or real class files.
- **Words on screen are plain and friendly.** No AI jargon ("model", "prompt", "LLM", "tokens"), and no blaming ("you failed", "wrong answer!"). Lino speaks in short, curious sentences.
- **Don't design things that aren't built yet.** See "Not in the app yet" at the end, such as coins, the shop, other lesson types, or deleting a module.

## The words we use

| Word | Meaning |
|---|---|
| **Module** | A whole set of study notes the student imported (an uploaded PDF or pasted text), split into concepts. |
| **Concept** | One topic inside a module, such as "Primary Keys". This is what the student teaches Lino. |
| **Library** | All of a student's modules. They import modules and choose (tick) which concepts to study here. No teaching here. |
| **Active Pool** | The modules being studied right now, **up to 3**. All teaching starts here. |
| **Session** | One sitting with Lino: a few lessons, then Lino's seatwork, then the results. |
| **Lesson** | Teaching Lino one concept by explaining it in your own words (the Feynman Essay, for now the only lesson type). |
| **Seatwork** | Lino's quiz at the end of a session. He answers questions from the notes using only what the student taught him. |
| **Review** | Teaching a concept again when Lino is due to forget it. |
| **Mastery Points (MP)** | Points per concept that grow as it is reviewed on time and fade slowly when overdue (never below 1). |
| **Rank** | The student's overall level of mastery, from Kindergarten to Professor (20 ranks). |
| **Title** | Earned per subject area, such as "Undergraduate in Databases". Never lost, but can get rusty. |

## Lino the Duck

- **Art:** a placeholder SVG Lino until Jacob's illustrations are ready (to be confirmed). Lino appears on most screens.
- **Expressions needed (required):** curious, happy, confused, thinking, sleepy ("taking a nap").
- **Growth stages (required):** Egg (before the first finished session), Duckling, Young Duck (Level 5), Adult Duck (Level 10).
- **Colour (required):** the student picks one of yellow, white, brown, grey, blue, or pink. **Name:** the student can rename him (up to 20 characters, "Lino" by default).
- **Speech bubbles:** Lino talks in a bubble on the planning, teaching, and results screens.

## Screens everywhere (required)

- **Navigation** between: Home (Active Pool), Library, Profile, plus Sign out. Your call: a top bar or a side bar. (A bottom bar on phones is deferred with the phone layout.)
- **Works on a laptop.** A phone layout is deferred for now (DEC-033 amendment, 2026-11-30); pages only need to avoid sideways scrolling in a narrow window.
- **"Lino is taking a nap"**: when the AI is unavailable, any screen that waits on Lino shows a sleepy Lino and "Lino is taking a nap. Please try again in a few minutes." with a Try again button. Nothing the student wrote is lost.
- **Loading:** Lino thinking while he listens or grades (it can take a few seconds).
- **Not signed in:** sends the student to Sign in.

---

## 1. Welcome, Sign up, Sign in

**Sign up** asks for:
- a username (3–30 letters, digits, or underscores)
- a password (8–128 characters)
- Lino's name (optional, "Lino" by default)
- Lino's colour (6 choices, yellow by default; show a little Lino in each colour)

Signing up signs the student in and goes to Home.

**Sign in:** a username and password. The student stays signed in for 30 days; there is no checkbox for this. A wrong login shows: "That username and password don't match."

**Errors** appear next to each field, for example "Use at least 8 characters."

**Sample:** username `sample_student`, Lino named "Quackers", blue.

## 2. Home: the Active Pool (the main screen)

**Shows:**
- Lino (stage and colour) with today's line, such as "Ready when you are! Let's learn together."
- The **streak** (for example "🔥 4 days") and the **level** with an XP bar.
- **The pool's modules (up to 3)**, each with a count of concepts that need fixing, are due, and are new (for example "Databases 101: 1 to fix · 3 due · 5 new"). Show these counts only when they are above 0.
- An empty slot for each free place ("Add a module from your Library").

**Actions:**
- **Start session (main button):** Lino plans up to 3 lessons for the student. Goes to Session plan (screen 5).
- **Choose what to teach:** goes to screen 4.
- **Remove a module from the pool:** confirm first ("Lino will remember what you taught him").

**States (required). Each has its own Lino line:**
- **Ready:** "Ready when you are! Let's learn together."
- **Catching up** (8 or more reviews overdue, so no new concepts today): "I've forgotten a few things. Let's review before we learn anything new!"
- **All caught up:** "We're all caught up! Come back when it's time for a review." It shows the next review day. Choose what to teach still works (extra practice).
- **Empty pool:** "Add a module to your Active Pool so we can study together!" with a button to the Library.
- **Nothing ticked:** "Tick some concepts in your Library so I have something to learn!"
- **A rank warning, if any:** a gentle note such as "Earn 6 more Mastery Points by 6 December to keep your rank." It never blocks anything.

## 3. Library

**Shows:** every module the student imported. Each one has:
- its title and subject area (for example "Databases")
- how many concepts it has, and how many are ticked
- whether it is in the Active Pool

**Actions:**
- **Import a module:** goes to Import (screen 3a).
- **Open a module** to see its concepts (screen 3b).
- **Add to Active Pool.** If the pool is full: "Your Active Pool already has 3 modules. Remove one to make room for this one."
- **Change the subject area.** The 12 areas are Programming, Data Structures & Algorithms, Databases, Networking, Operating Systems, Web Development, Software Engineering, Cybersecurity, Artificial Intelligence, Computer Hardware, IT & Society, and General Computing.

**Empty state:** no modules yet. Lino invites the student to import their first notes.

### 3a. Import a module

1. **Upload a PDF or paste text.** Limits:
   - PDFs only: text-based, in English, up to 5 MB and 100 pages
   - 100–10,000 words
2. **Checking:** Lino reads the notes (a loading state), then the app checks that it's CS/IT material and splits it into concepts.
3. **Preview:**
   - a suggested title (editable)
   - the suggested subject area (changeable)
   - the list of concepts found, each with its title, a short part of its text, and its key terms
   - any parts that were skipped
4. **Save to Library.**

Required messages:
- "This file isn't a PDF."
- "This PDF is password-protected."
- "This PDF is damaged and can't be opened."
- "This PDF's pages are images, so its text can't be read. Try a text-based PDF, or copy and paste the text instead."
- too many pages, too few or too many words
- "This doesn't look like computer science or IT material. Bybe works with CS and IT topics, so please try a different file or text."

When the AI is unavailable, the app still splits the notes on its own. Show a small note that the split may be rougher, so the student checks it.

### 3b. Module details

- The module's concepts in order, each with a **tick box** (ticked = studied).
- **Ticking only works while the module is out of the Active Pool (required).** While it's in the pool, the boxes are locked, with: "Remove this module from your Active Pool to change its concepts."
- A concept can be opened to read its notes and key terms.

## 4. Choose what to teach

Step by step (required, "progressive disclosure"):

1. **Pick one module from the Active Pool.** Each shows its counts (to fix, due, new).
2. **See its ticked concepts in groups,** most important first:
   - **Needs fixing:** Lino has a wrong idea about it.
   - **Due:** with "2 days overdue" where it applies.
   - **New:** never taught yet.
   - **Practice:** not due yet; extra practice is allowed.

   Each concept shows its Mastery Points.
3. **Tick 1 to 6 concepts,** then press **Start**. This goes to the Session plan, with Lino's line: "You picked today's lessons. Let's go!"

Error: "Choose 1 to 6 ticked concepts from this module to teach."

## 5. Session plan

- **Shows:** the lessons planned (up to 3 from Start session, or 1–6 chosen). Each lesson shows:
  - the concept and module titles
  - a tag: **New**, **Review**, **Needs fixing** or **Practice**
  - Lino's line for that lesson, such as "Ooh, Primary Keys! Can you teach me that one?" or "I think I remember Normalization... can you remind me?"
- **Actions:** begin the first lesson.
- The plan stays the same if the page is refreshed.

## 6. Teaching (one lesson), the heart of the app

**Lay it out as a conversation (chat bubbles), not a single essay box.** DEC-031 (accepted 2026-11-29) merges the Feynman Essay and Socratic Back-and-Forth into one lesson, **Teach Lino**:
- Lino asks "What is *concept*?" and the student explains in their own words, at any length.
- Then the student and Lino go back and forth until Lino has no questions left.

Today's backend already supports the start of this: the student's first explanation, Lino's reply, then "Answer Lino" as another turn on the same concept. DEC-031 also adds **Knowledge Check** later (Phase 6):
- Once per session, just before seatwork, the student picks one of the concepts they taught and asks Lino one question about it.
- If his answer shows a gap, the student can "Fix it", or they can skip the check.

Leave room for it between the last lesson and seatwork, but don't design it in detail yet.

**Required:**
- **The current concept's title at the top** (the project owner's requirement). It changes when the session moves to the next concept.
- **A message box** for the explanation, with a live word count. Today it takes 25–600 words; DEC-031 lowers the minimum (in Phase 6, or earlier if decided at `PROPOSE: Phase 7`) for the first message.
- **Lino** listening, with his reply in a speech bubble after the student sends their explanation.
- **Progress through the session,** for example "Lesson 2 of 3".
- **The seatwork questions are never shown while teaching.**
- **The screen has a slot for the lesson type's own part.** Only the Feynman Essay exists now, but Phase 6 adds other lesson types (a back-and-forth chat, flashcards, a flowchart) to the same frame. Design the frame (title, Lino, progress, next) separately from the writing area.

**The flow:**
1. **The student writes and sends.**
2. **Lino thinks** (loading).
3. **Lino replies** in 1–3 curious sentences, often ending with one question, such as "So a primary key is like a name tag for each row? What happens if two rows have the same one?"
4. **The student chooses:**
   - **Answer Lino:** reply to his question, or add more about the same concept. This is another turn in the conversation.
   - **Next concept**
   - **Finish session:** goes to Seatwork.

**Messages when an explanation is sent back (required):**
- "Please write at least 25 words (you wrote 12)."
- "Please keep it to 600 words or fewer."
- "Please explain it in English."
- "Please keep your explanation respectful and remove any rude words."
- "This looks copied from your notes. Try explaining it in your own words."
- an off-topic explanation is sent back with a friendly message
- after 6 lessons: "This session already has 6 lessons. Finish it to see how Lino does!"

**Your call:**
- whether there is a "need a hint?" button showing the concept's key terms (not decided yet)
- whether a small "how simple was your explanation" note appears (it never affects rewards)

## 7. Seatwork and results

**The seatwork reveal (required):** Lino "takes his quiz" (loading while grading), then the answers are revealed one by one. For each question it shows:
- the question
- **Lino's answer**, made from what the student taught him
- a result:
  - **Correct**
  - **Not taught:** "You didn't tell me about this one yet!"
  - **Unsure:** "Hmm, I'm not sure about this one." It isn't counted in the score.
  - **Wrong:** shown with what the notes say. It appears only when the same mistake showed up while teaching.

**Then the results:**
- **Lino's score**, for example "5 out of 6", per concept and for the whole session.
- **Lino's summary**, such as "Thank you for teaching me today!"
- **XP earned,** broken down:
  - teaching
  - seatwork
  - improvement, compared with the last time
  - "×2 first session of the day" when it applies
- **Moments to celebrate (required when they happen):**
  - a level up
  - Lino growing (Egg to Duckling, and so on)
  - the streak going up
  - a rank up
  - a title earned, upgraded or polished

  Your call: pop-ups, confetti, or a sequence of cards.
- **Actions:** back to Home, or start another session.

**If grading fails** ("Lino is taking a nap"), the session stays open, and the student can finish it later and still earn full XP.

## 8. Profile

**Shows:**
- **Lino:** his name, colour and growth stage. The student can **rename him and change his colour.**
- **Level and XP:** the current level and an XP bar. Level 2 takes 250 XP, and each later level takes 60 XP more than the one before (310, then 370…).
- **Streak:** current and best.
- **Rank:** the rank name, its tier, the Mastery Points total, and the points needed for the next rank.
  - Sample: "Junior High School II · 52 MP · 13 more for Junior High School III".
  - The rank warning, if any, with the day.
- **Titles:** up to 3 shown, such as "Undergraduate in Databases". Each is **polished** or **rusty**, with a hint for a rusty one, such as "Review 16 Databases concepts to polish it!" Also a "see all titles" option.
  - If the student has no titles yet, show the closest one to earn.

## Sample data to use

- **Student:** `sample_student`, Lino named "Quackers" (blue), Level 3, 🔥 4-day streak (best 9), rank Junior High School II (52 MP).
- **Modules:**
  - "Databases 101" (Databases, 9 concepts: Primary Keys, Foreign Keys, Normalization, Joins…)
  - "Intro to Python" (Programming, 7 concepts: Variables, Loops, Functions…)
  - "Networking Basics" (Networking, 6 concepts, in the Library but not in the pool)
- **Title:** "Undergraduate in Databases" (polished).

## Not in the app yet (don't design these now)

- **Phase 8:** coins, the wallet, the shop/Marketplace, Streak Freezes, sharing modules with others.
- **Phase 6:** the other lesson types, such as Knowledge Check, Lino's Mind Trace flowcharts, Analogy Craft and Jargon Buster. The teaching screen only needs a slot for them.
- **Not built in the backend yet:**
  - deleting or renaming a module after saving
  - a list of past sessions
  - changing the password
  - leaderboards
  - teachers or classes
