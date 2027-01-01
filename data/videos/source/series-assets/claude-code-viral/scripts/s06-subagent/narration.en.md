# English narration: Read Dozens of Files Without Flooding Your Chat: Call a Second Claude

## P0 A Stuffed Chat Window

> Frame: A thick stack of files slides onto the desk. In the main chat window, file readouts scroll up until the window packs full, with one highlighted answer sitting at the bottom while your pointer drags the long scrollbar to find it. Next shot: a blank small window slides in from the right with a second Claude inside.

- [p0-01] Look at this chat window, packed wall to wall with files AI flipped through.
- [p0-02] As the project grows, chasing one bug often means AI has to read through file after file.
- [p0-03] The answer you need is usually one sentence.
- [p0-04] Every page it read stays stuck in chat, so finding that line takes effort.
- [p0-05] How do you get the grunt work done without stuffing the main window?
- [p0-06] Call in a second Claude. It's called a subagent, and it gets a blank window of its own.

## P1 Separate Chat, One-Line Return

> Frame: The tool list adds one line: task. The main Claude delegates, and from the right slides a small loop cord, a second Claude, and a blank window next to that stack of files. The second Claude flips through the stack inside its window, then both the helper and its window slide back off-screen, leaving a single highlighted note flying into main chat.

- [p1-01] This time, the tool list gains one line: delegate a subtask.
- [p1-02] The harness around the model spins up another loop and calls in a second Claude.

- [p1-03] That second Claude gets a blank window.
- [p1-04] It can't see a single word from your main chat.
- [p1-05] It sees only the task it was handed, then digs through files and code in its own small window.
- [p1-06] However many rounds it takes, all the clutter stays in that small window.
- [p1-07] Once it finds the answer, its window closes, and only that final sentence flies back.
- [p1-08] None of the files it dug through ever enter your main conversation.

## P2 Scouting a Bug in the Smallest Version

> Frame: A stack of project scripts spreads across the desk beside a terminal error block. You send the request to main chat; instead of reading files itself, main Claude sends a task card. The second Claude rolls in with its blank window, checks the configs and scripts, and returns one highlighted line. Flash a quick counterexample: without that line, main Claude stalls with a question mark; once the note lands, main Claude edits the broken script and passes tests cleanly.

- [p2-01] Take the smallest version, the one built for teaching, and run it on our project.
- [p2-02] You say: find out which test tool this project uses, then fix that cross-file bug.
- [p2-03] The main Claude doesn't rush to dig through files itself. First, it sends a second Claude to scout.

- [p2-04] In its blank window, the second Claude flips through configs and a stack of scripts.
- [p2-05] When it finishes, it brings back one line: the test tool, and where the bug lives.
- [p2-06] The main Claude never opened any of those files.
- [p2-07] Without that conclusion, it wouldn't know which test command to run or which file to open.
- [p2-08] With that line in hand, it goes straight to the broken file, fixes it, and the tests pass. The main window stays clean throughout.

## P3 Separate Windows, Same Disk

> Frame: The second Claude edits string_tools.py in the project folder; cut back to main chat, and main Claude opens the same folder to see the edited file. Next, a command from the second Claude routes through the breaker box. Show nesting depth: the smallest version omits task from the helper's tool list, capping at one layer, while real Claude Code allows three layers before blocking a fourth. End on the built-in search helper with edit tools grayed out and a usage bar ticking down.

- [p3-01] Don't relax too fast. This separation isn't total.
- [p3-02] First, only the windows are separate. The folder on disk is still the same one.
- [p3-03] If the helper edits a file over there, the main Claude sees the change when it opens that file.
- [p3-04] Since it's touching the same files, the second Claude also has to clear the permission check before every action.

- [p3-05] Second, there's a cap on helpers spawning more helpers.
- [p3-06] The smallest version allows just one layer. The helper doesn't get the delegate tool, so this can't go on forever.
- [p3-07] Claude Code itself defaults to three layers, and stops right there.

- [p3-08] The built-in helper for searching code is on an even shorter leash.
- [p3-09] Edit tools stay off by default, so it only investigates and reports back.
- [p3-10] Still, don't forget: every page a helper reads counts against your usage too.

## P4 Rules Shouldn't Be Re-Read Every Time

> Frame: The small window slides away, leaving main chat clean with one answer while your pointer sits outside the tray. Next shot: three thick handbooks for frontend, database, and backend design slide to the corner of the desk and shake the main window full when shoved inside.

- [p4-01] Hand the digging to a helper, and you stop hunting for answers in walls of logs.
- [p4-02] Your main window is saved for the decisions that matter.

- [p4-03] A helper is fine for a one-off lookup. But what about the project rules that apply to every edit?
- [p4-04] There's one set of rules for the frontend, one for the database, and another for backend design.
- [p4-05] Stuff them all in up front, and the window fills up. Leave them out, and it might make things up. So how do you load them?

- [p4-06] This episode draws on the open-source course Learn Claude Code.
