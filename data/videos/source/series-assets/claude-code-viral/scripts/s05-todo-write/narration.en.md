# English narration: AI Keeps Forgetting Your First Request. Will a Checklist Fix It?

## P0 Drifting Off Course

> Frame: Messily named Python files spread across the project folder. You drop a three-step request into chat. AI renames three files, hits two test errors, fixes both, and quits while the rest keep their old names. Next shot: a paper checklist with small checkboxes slides in and sticks beside the window.

- [p0-01] Here's what AI hands back: every error is fixed, yet several files were never renamed.
- [p0-02] You gave three steps: rename every Python file, run the tests, and fix what fails.
- [p0-03] It renamed three files, fixed two errors, and called it done.
- [p0-04] Why does it forget your first request halfway through?
- [p0-05] The fix sounds low-tech: tape a checklist beside the window.

## P1 Still There, Just Buried

> Frame: Push in on the conversation window. Your opening line stays untouched at the very top, yet fades dimmer and dimmer as file reads, test runs, and errors stack below it. Your pointer stops reaching in to nudge chat and steps back outside the rim as the Harness plate pushes forward.

- [p1-01] It isn't slacking on purpose.
- [p1-02] Every round, it gets the full conversation, so your first line is still there.
- [p1-03] But every edit and every test run piles more output into the conversation.
- [p1-04] As errors stack up, that opening request carries less and less weight.

- [p1-05] So it chases the error right in front of it, forgetting step one isn't done.
- [p1-06] Before, you hovered by the screen, jumping in to remind it.
- [p1-07] Now the harness around the model takes over that reminder job.

## P2 A Checklist, Plus a Sticky Note

> Frame: The tool list adds todo_write, and a paper checklist sticks to the right edge of chat. Run the rename job again: Claude lists the steps and marks only step one in progress. On file three, an error hits; across three rounds of bug fixes, it never updates the list as the flip counter ticks 1, 2, 3. At the end of round three, a pale green sticky note slaps onto the result. Claude looks back at the checklist, spots step one still unchecked, renames the remaining files, checks it off, and finishes the rest.

- [p2-01] The fix is surprisingly simple.
- [p2-02] Add a checklist tool to the tool list, and tape the checklist up beside the window.
- [p2-03] Before touching anything, the model breaks the whole job into steps and writes them down.
- [p2-04] Each item has only three states: pending, in progress, or done.

- [p2-05] The rule is simple too: only one item can be in progress at a time.
- [p2-06] Let's run that same rename job again.
- [p2-07] This time, it writes the steps first and marks renaming in progress before starting.
- [p2-08] On the third file an error pops up, and it spends three rounds fixing bugs, forgetting to update the checklist.

- [p2-09] Right at the end of round three, a sticky note slaps onto the result.
- [p2-10] All it says is: update your checklist.
- [p2-11] The model reads the note, glances at the checklist, and only then notices step one is still unchecked.
- [p2-12] Without that sticky note, it might have fixed the bugs and quit again.
- [p2-13] Seeing that unchecked line, it goes back, renames the rest of the files, and works through every step.

## P3 Planning Only, and What Replaced It

> Frame: Push in on the checklist beside the window: no cord connects it to the terminal, while real edits still run through the power strip. Cut to real Claude Code: the single checklist card leaves as four task cards labeled Create, View, Update, and List appear, then flip face down beside a newer model with a tag reading Turn on manually when needed.

- [p3-01] This tool is a bit unusual.
- [p3-02] It doesn't let the agent do anything it couldn't do before.
- [p3-03] Reading files, editing, and testing still use the same tools as before.
- [p3-04] All the checklist adds is a visible plan that nudges it to check back.

- [p3-05] In Claude Code itself, things have already moved a step further.
- [p3-06] The old checklist tool is now off by default, replaced by a set of four task tools.
- [p3-07] More to the point, newer models keep track of multi-step work on their own.
- [p3-08] Tool descriptions and reminders eat up room, so on newer models, even those four stay off by default.

## P4 Paper Can Nudge, Not Stop

> Frame: The checklist hangs beside chat with box one still blank, yet Claude stops asking for tools and halts while the paper merely rustles. Cut to the window closing as the checklist fades out, followed by a towering stack of source files dumping straight into chat and filling it to the top.

- [p4-01] So does taping up a checklist actually work?
- [p4-02] The job of reminding AI about your first request now belongs to that checklist beside the window.
- [p4-03] But a checklist can only nudge. If the model decides to quit early, that piece of paper can't stop it.
- [p4-04] Actually blocking an early exit takes something else.

- [p4-05] And in the smallest version, the one built for teaching, the checklist lives only in this chat's memory. Close the window, and it's gone.
- [p4-06] Chase a bigger bug, dump a pile of source files into the window, and the checklist gets buried too.

- [p4-07] This episode draws on the open-source course Learn Claude Code.
