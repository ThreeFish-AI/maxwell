# English narration: Add Logs and Checks to Your AI Without Touching the Loop

## P0 Chores After Every Edit

> Frame: The project folder sits on the laptop. Right after AI edits a file, your pointer handles the extra chores one by one: jotting a log entry, saving a copy, counting runs. Cut to the cord on the tray: four metal clips drop from above and snap onto four spots outside the cord as a dark tag pops up: Hook.

- [p0-01] Here are the chores piling up on your desk after AI edits a file.
- [p0-02] Log the change, save a copy, count the commands. Miss one, and you're blind if things break.
- [p0-03] How do you get those chores to run on their own, without touching the loop AI works in?
- [p0-04] Leave a few spots outside the loop for snapping on clips. Those clips are called hooks.

## P1 Clip Outside the Loop, Never Inside

> Frame: Show the bad way first: Logs and Auto backup blocks cram into the cord until it bulges. Then the cord snaps clean and straight. The permission check shrinks into a clip, lifts out of the cord, and snaps onto the before-action spot. Another clip snaps beside it, then lifts right off.

- [p1-01] Whenever people wanted logs or backups, they stuffed code into the loop until it swelled past recognition.
- [p1-02] Outside the model, the harness takes a cleaner route.
- [p1-03] It still asks the model, runs a tool, and sends back the result. At fixed spots, it just calls on the clips outside.
- [p1-04] Whatever runs on a clip is none of the loop's business.

- [p1-05] In the smallest version, the one built for teaching, even permission checks move out as an ordinary clip.
- [p1-06] Need another check? Snap on a clip. Done with it? Pull it right off.

## P2 Four Spots Along the Cord

> Frame: Overhead shot of the cord with four highlighted spots: Entry, Before action, After action, and When it tries to stop. Walk two runs on the project. Reading README.md triggers the entry clip to log the folder, clears the permission clip, fires the log clip, checks output size on the after-action gauge, and counts calls on the stop clip, which can also send feedback to keep the loop going. Deleting a temp file triggers the permission clip to drop an approval card; click Deny, and both the log clip and tool stay idle.

- [p2-01] The smallest version leaves just four clip spots.
- [p2-02] Entry, before action, after action, and right when it tries to stop.
- [p2-03] Back to our small project to see all four work.

- [p2-04] Ask it to read the docs. The entry clip logs the current folder and lets your message through.
- [p2-05] The model wants to read the file. At the before-action spot, two clips run, one after the other.
- [p2-06] The permission clip sees it's in bounds and clears it. The log clip jots down a line.

- [p2-07] Switch to deleting a temp file. The permission clip drops an approval card, and you click Deny.
- [p2-08] Once it says stop, the log clip behind it skips, and the tool never runs.
- [p2-09] The reason for the refusal goes straight back into the conversation.

- [p2-10] If the call gets through, the tool runs. Then the after-action clip steps in.
- [p2-11] It checks how long the result is. If it's too long, you get a warning, but the text still goes back into the conversation.
- [p2-12] When the model asks for no more tools and tries to quit, the last clip steps up.
- [p2-13] Normally it just counts tool calls, logs the total, and lets it stop.
- [p2-14] But if that clip sends back even one line, the loop has to keep turning.

## P3 Clips Always Fire, Plus Two Traps

> Frame: First, chat shows "remember to format after editing," yet Claude stops without formatting. Cut to an after-action clip snapping cleanly after every edit. Dark tags flash session start, folder change, compaction, web requests, and asking another model. Then show two traps: a slow clip stalling the cord, a broken clip splitting open to let a command slip past, and two clips at the same spot running in parallel so logging finishes even when the blocker stops the command.

- [p3-01] Why use clips instead of just telling Claude in chat?
- [p3-02] Once it gets busy, the model can forget what you said in the chat. Following through is left to chance.
- [p3-03] A hook is clipped right onto the outside of the loop.
- [p3-04] Reach that spot, and the clip fires every time, without waiting for the model to remember.

- [p3-05] The real Claude Code has far more than four spots: when a session starts, when it switches folders, even when a long conversation gets compacted.
- [p3-06] Clips aren't just local commands either. They can send web requests, or ask another model to check.

- [p3-07] Still, watch out for two real traps.
- [p3-08] A slow clip stalls every action. Worse, a broken clip usually lets the call slip through.
- [p3-09] In Claude Code itself, clips at the same spot all start at once. Even if one blocks the action, the logging clip still finishes.

## P4 Rules Hold, Until Tasks Run Long

> Frame: Clips sit neatly outside a smooth cord while your pointer rests outside the tray. Cut to a row of inconsistently named Python files on the desk: after file three, two errors bounce back into chat as your original request at the top of the window fades out.

- [p4-01] Logs, backups, and call counts are now handled by clips outside the loop.
- [p4-02] The tools are handy, and the rules are set.
- [p4-03] Stretch the job out, though, and two errors pop up midway.
- [p4-04] Busy fixing those, it completely forgets what you asked for at the start.

- [p4-05] This episode draws on the open-source course Learn Claude Code.
