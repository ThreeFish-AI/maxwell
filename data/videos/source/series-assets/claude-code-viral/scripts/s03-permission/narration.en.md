# English narration: Before AI Touches Your Files, Put Three Gates in Front of It

## P0 Clean Up the Project

> Frame: The multi-file project sits on the laptop, with a temporary test.txt mixed in. Your pointer drops in "help me clean up the project." With nothing guarding the cord, rm -rf / races toward the Enter key and freezes one frame before impact. Your pointer stops beside Enter as a dark tag pops up: Three permission gates.

- [p0-01] Here's a totally ordinary request: help me clean up the project.
- [p0-02] With nothing guarding your computer, AI could hand back a wipe-the-drive command.
- [p0-03] One more second, and Enter would have been pressed.
- [p0-04] How do you block danger without watching every single command?
- [p0-05] The answer is three permission gates, set up before anything runs.

## P1 Boundaries Live in Code, Not Reminders

> Frame: Full view of the tray. "Please don't delete anything by mistake" floats in chat. Claude nods, then sends a delete command straight through anyway. A three-slot breaker box drops onto the cord between Claude and the power strip, inside the harness rim, with slots 1, 2, and 3 lighting up in order.

- [p1-01] Many people think that if you tell AI up front not to delete things, it will just obey.
- [p1-02] Sadly, a reminder is just text it reads.
- [p1-03] Real boundaries must be enforced in code by the harness around the model.

- [p1-04] The check sits in one fixed spot: after the model hands over its request slip, before your computer does anything.
- [p1-05] Still the same loop: ask the model, run a tool, send back the result.
- [p1-06] The only difference is a breaker box with three slots, sitting right on that cord.
- [p1-07] Every tool call passes through it, slot by slot.

## P2 How the Three Gates Sort Calls

> Frame: Push in on the three-slot breaker box and run four actions on the project. Creating test.txt sails past all three slots cleanly. Running rm -rf / trips slot one on impact and bounces back. Deleting test.txt clears slot one, gets caught at slot two, and triggers slot three to drop an approval card that pauses the cord. Click Deny, and the refusal flies back to chat; try again, and the gate stops it again. Writing into /etc catches at slot two and drops a card as well.

- [p2-01] Let's run four actions on our small project.
- [p2-02] First, creating a temp file inside the project clears all three slots without stopping.
- [p2-03] Second, if a command tries to wipe the drive or grab admin rights, slot one trips.
- [p2-04] Slot one is a hard deny list. Anything on that list gets blocked, without even asking you.

- [p2-05] Third, tell it to delete that temp file.
- [p2-06] Slot one lets it by, then slot two spots a delete command and grabs it.
- [p2-07] Slot three takes over and drops an approval card, and everything stops and waits for you.
- [p2-08] It runs only if you click Allow. Click Deny, and the refusal goes back into the conversation.
- [p2-09] Seeing that, the model may try another way. If it sends the same thing again, the gate stops it and asks you again.

- [p2-10] Fourth, it tries the file-writing tool on a system folder. Slot two catches that as well, and a card pops up to ask you.
- [p2-11] The order is fixed: hard denials first, then the rules. A match means it asks you, and everything else goes straight through.

## P3 Real Claude Code, and Its Limits

> Frame: Run the temp-file delete in the real Claude Code tray: dark tags show Deny, then Ask, then Allow, with a deny hit bouncing straight back. A toggle switch drops in set to Auto mode, showing another model reviewing calls in the background; flip it to Manual mode, and the approval card drops. Next to the laptop, a tag reads System sandbox, turned on manually. Cut back to slot one of the smallest version: two letters swap in the wipe command, slipping past slot one before slot two catches it.

- [p3-01] Now put that temp-file delete into Claude Code itself.
- [p3-02] Its rules run in strict order: deny first, ask next, allow last.
- [p3-03] Hit a deny rule, and a narrower allow rule written later still can't override it.

- [p3-04] Newer versions start in auto mode: another model does the reviewing in the background, so you normally won't see a card.
- [p3-05] Want to approve things yourself? Switch to manual mode, and it asks you before most edits and commands.
- [p3-06] Want to limit which files and networks its commands can reach? You have to turn on the system sandbox yourself.

- [p3-07] Here's the honest part: in the smallest version, the one built for teaching, that deny list only matches exact text. It's no real security boundary.
- [p3-08] Swap two letters in a wipe command, and slot one won't even spot it.
- [p3-09] Even with the real Claude Code, don't bet everything on one rule when important folders are involved.

## P4 The Loop Is Getting Crowded

> Frame: All three breaker slots stay lit as your pointer steps outside the tray, moving in only when an approval card drops. Then three small blocks labeled Logs, Auto backup, and Alerts cram straight into the loop cord itself, swelling and twisting the line until it freezes.

- [p4-01] With these three gates in place, you stop watching every command like a hawk.
- [p4-02] The code stops dangerous commands outright. If it's unsure, a card pops up and waits for you. Small jobs just go through.

- [p4-03] But a new problem shows up right away.
- [p4-04] That permission check was wired straight into the loop.
- [p4-05] Want logs before and after actions, or auto backups after edits? Do you stuff those in too?
- [p4-06] Keep cramming things in, and that clean core loop swells past recognition.

- [p4-07] This episode draws on the open-source course Learn Claude Code.
