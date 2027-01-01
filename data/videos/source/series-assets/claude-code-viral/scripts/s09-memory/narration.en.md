# English narration: Close the Window and AI Forgets. Here's How a Memory Box Fixes It

## P0 Repeating Your Habits Every Morning

> Frame: The project chat window clicks shut, then reopens blank the next morning. Your pointer types "use tabs for indentation, no fake databases in tests" yet again while Claude stalls with a question mark. Next shot: the same cream memory box from the tray slides up beside the window.

- [p0-01] Here's what you're typing again in a brand-new window: use tabs for indentation, no fake databases in tests.
- [p0-02] You told it yesterday. Open a new window today, and AI has forgotten it all.
- [p0-03] How do you carry useful habits into future chats without stuffing every old detail inside?
- [p0-04] Keep a memory box right outside the window.

## P1 Windows Empty Out, the Box Stays

> Frame: The chat window shuts and clears, while the memory box sits untouched on the tray. Its lid lifts: a MEMORY.md index card stands in front, followed by single-page note cards. Flash a counterexample pouring the whole box into chat and stuffing it full; next shot opens the lid halfway, reads the index card, and pulls out just two thin cards.

- [p1-01] Outside the window, the harness around the model keeps a separate memory box.
- [p1-02] Close the window, and every chat bubble is gone. The box on the desk stays.
- [p1-03] Each card in that box is its own file on disk.
- [p1-04] The front card is the index, with one line for each of the others.

- [p1-05] Why not dump every memory into one big file and load all of it every time?
- [p1-06] Once notes pile up, unrelated memories tag along on every turn and eat up window space.
- [p1-07] The box has one rule: normally, read only the index, and pull a full card when it's needed.

## P2 Saving and Pulling Cards in the Smallest Version

> Frame: Walk two days on the project. After day one, chat holds a long-term habit "indent every line with tabs" and a one-off rule "don't create new files in this chat." At turn end, the program scans the chat: the habit slides into the box as a card and updates the index, while the one-off rule bounces off the rim. Next morning in a blank window, you ask which indentation you prefer. Before answering, Claude checks the index card and pulls only the matching card, answering accurately; flash a counterexample with that card removed where Claude shows a question mark. Finally, your pointer creates a file cleanly, confirming yesterday's one-off rule stayed out.

- [p2-01] With the smallest version, the one built for teaching, you happen to mention two things today.
- [p2-02] One is a lasting habit: for the spacing at the start of each line, called indentation, always use tabs.
- [p2-03] The other is a one-off request: don't create new files in this chat.

- [p2-04] When the turn wraps up, the program scans back through what you just discussed.
- [p2-05] A lasting habit goes on a card in the box, and the index gets updated too.
- [p2-06] But the one-off request only covers this chat, so it's kept out of the box.

- [p2-07] The next day, you open a new window. It's completely blank.
- [p2-08] You ask: what indentation do I like in my code?
- [p2-09] Before Claude answers, the program has it check the index and pick the most relevant cards.
- [p2-10] It skips everything unrelated, pulls only the indentation card into view, and nails the answer.
- [p2-11] Without that card, Claude in its fresh window wouldn't have a clue.
- [p2-12] Yesterday's one-off restriction never snuck in either, so creating files works fine today.

## P3 Two Kinds of Memory in Real Claude Code

> Frame: First shot shows your handwritten CLAUDE.md project card standing outside the box and sliding straight into every new window. Second shot returns to the same undivided memory box holding notes Claude jots as it works, reading only the start of the index at launch and opening detailed cards with the file reader when needed. Then show two limits: a fresh user message overrides an old card, and a card saying "don't touch sensitive folders" fails to stop a command until the breaker box trips.

- [p3-01] In Claude Code itself, memory outside the window splits into two parts.
- [p3-02] One is the project instruction file you write by hand, loaded automatically every time a window opens.
- [p3-03] The other is notes it jots down while working: it reads the top of the index at launch and opens detailed cards when needed.

- [p3-04] Still, keep two limits straight when you use them.
- [p3-05] First, cards are only background context. The smallest version states plainly: if a card clashes with what you say now, you win.
- [p3-06] Second, both your instruction file and its own notes are just words it reads. They can't stop it.
- [p3-07] For anything it must never touch, you still need permissions, and checks that run before it acts.

## P4 It Remembers Habits, Not Project Order

> Frame: The memory box stands steady outside the window as a new chat gets tabs right and your pointer rests outside the tray. Next shot: four loose white cards for building the backend land on the desk, labeled database tables, backend service, docs, and tests, with nothing showing which waits on which.

- [p4-01] With a memory box outside the window, you don't have to explain your habits every day.
- [p4-02] Still, that box stores preferences and background context.

- [p4-03] Now our project needs a real backend: build the database tables first, then write the service and docs, and add tests last.
- [p4-04] A memory box alone can't track which step waits on which, or where to pick up tomorrow after a shutdown.

- [p4-05] This episode draws on the open-source course Learn Claude Code.
