# English narration: Your Chat Is Full. How Does AI Make Room Without Losing Track?

## P0 Hitting the Ceiling

> Frame: Thick docs, source files, and test logs spread across the project desk. Chat scrolls to the very top, a dark frame bounces back the next request, and the error prompt is too long pops onto the screen. Your pointer steps back, opens a blank window, and starts retyping the whole backstory.

- [p0-01] Here's the error that suddenly pops up halfway through a job: prompt is too long.
- [p0-02] Once the chat fills up, your request gets turned away at the door.
- [p0-03] Before, you had one clumsy fix: open a new window and explain everything from scratch.
- [p0-04] Why does a chat fill up like this?
- [p0-05] And how can AI make room by itself, without closing the window or losing the thread?

## P1 A Scratchpad With Fixed Edges

> Frame: The chat window unfolds into one fixed-size scratchpad packed edge to edge: your messages at the top, followed by huge blocks of file reads and long test logs. Every time Claude answers, the whole scratchpad has to be handed over again.

- [p1-01] Picture your chat window as a fixed-size scratchpad sitting in front of the model.
- [p1-02] Everything goes on it in order: your messages, its replies, files read, and test logs.
- [p1-03] Before each new step, the model has to read the whole pad all over again.

- [p1-04] What eats up the room usually isn't the lines you typed.
- [p1-05] Read one long file, or run all the tests, and one big block of output covers most of the pad.
- [p1-06] Once the pad fills up, the harness around the model has to clear space before asking again.

## P2 Move Out What You Can Fetch Back, Summarize Last

> Frame: Counterexample first: the whole scratchpad crumples into a ball as tiny text scraps spill out. Cut to a three-drawer cabinet sliding beside chat. Walk through reading five docs and analyzing a big file in the smallest version: huge outputs slide into drawer one, leaving a short preview and highlighted file path, with a one-second flash showing Claude stalling if the path disappears. Older tool outputs slide into drawer two, keeping only the latest few. If space is still tight, the full transcript saves into drawer three before the model writes a short summary with your current request pinned at the top.

- [p2-01] When it's full, many people's first instinct is to have the model summarize everything so far.
- [p2-02] But summarizing costs an extra model call and always drops details.
- [p2-03] The smarter order goes in steps: move out what you can fetch back, and summarize only as a last resort.

- [p2-04] Take the smallest version, the one built for teaching. It reads five documents, then digs into one big file, and the window is nearly full.
- [p2-05] First trick: anything oversized goes into a drawer.
- [p2-06] A huge file readout gets saved to disk and tucked inside the drawer cabinet beside the window.
- [p2-07] In the window, only a short preview stays, plus the address of the drawer.

- [p2-08] That address matters.
- [p2-09] If the model later needs to double-check one field, it follows the address and reads it back.
- [p2-10] Just throw the result away, and later on the model is flying blind.

- [p2-11] Second trick: older results go into the drawer too.
- [p2-12] The window keeps only the latest few. Each earlier one is swapped for a single line saying where it's stored.
- [p2-13] So far, no originals are lost, and it hasn't cost a single extra call to the model.

- [p2-14] Still out of room after moving those? Only then does it ask the model for a summary.
- [p2-15] First it saves the full transcript, then summarizes the goal, edited files, and what's left.
- [p2-16] Your current request gets pinned separately at the very top, so it doesn't get squeezed out.

## P3 Compaction in Real Claude Code, and Its Catch

> Frame: Cut to the real Claude Code window: nearing full, chat automatically compacts into a summary, then reloads CLAUDE.md and Claude's notes from disk; your pointer also runs /compact with a focus phrase. Next shot shows two catches: casual earlier remarks fade out with old bubbles, and a massive file refills the window right after compaction until an error stops the loop after a few tries.

- [p3-01] When room runs low, the real Claude Code automatically squeezes the old conversation into a summary. That's called compaction.
- [p3-02] You can also trigger compaction yourself and tell it which details to keep.
- [p3-03] Right afterward, your project instructions and its own notes load fresh from disk.

- [p3-04] Still, compaction has real drawbacks.
- [p3-05] Once it reaches the summary step, small requests you mentioned in passing earlier can get lost.
- [p3-06] If one giant file fills the window again right after compacting, Claude Code tries a few times, then stops with an error. It won't loop forever.

## P4 Close the Window, and It's Still Gone

> Frame: The drawer cabinet closes neatly as the compacted chat finishes cleanly and your pointer waits outside the tray. Cut to the window clicking shut; open a fresh window tomorrow and every word is gone. The camera pans to the corner of the desk where a closed memory box sits quietly.

- [p4-01] Now the window makes its own room, so on long jobs you mostly won't have to start over midway.
- [p4-02] That keeps this one window alive.

- [p4-03] But it only covers this single conversation.
- [p4-04] Close the window today, open a new one tomorrow, and everything you discussed is gone.
- [p4-05] Do you really have to explain your coding habits and project rules all over again?

- [p4-06] This episode draws on the open-source course Learn Claude Code.
