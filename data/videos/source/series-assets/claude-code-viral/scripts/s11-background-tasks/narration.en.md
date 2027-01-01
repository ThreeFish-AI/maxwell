# English narration: The Install Takes Five Minutes. Does AI Have to Just Sit There?

## P0 A Frozen Progress Bar

> Frame: On the growing backend project, npm install crawls halfway across the laptop screen while the cord arrow freezes in front of the laptop and package.json sits untouched beside it. Cut to the second shot: the install keeps spinning in the laptop background as a pager stamped bg_0001 slides over to Claude, the cord resumes moving, and package.json finishes with an ink check.

- [p0-01] Here's a frozen progress bar on your computer: AI is downloading the parts your project needs. It's called installing dependencies.
- [p0-02] A config file sits right next to it ready to read, yet AI won't budge.
- [p0-03] Does AI really have to sit there waiting on one slow command?
- [p0-04] No. Hand it a restaurant pager, and send the slow work to the background.

## P1 Slow Commands Freeze the Whole Table

> Frame: Cut back to a synchronous tray. Reading a normal file finishes in a blink while the cord glides on. Switch to installing dependencies and full test suites: the progress bar stretches out, freezing the cord in front of the laptop while the tool list and chat wait idle and your pointer hovers outside. Next shot: the slow command runs on the laptop while a pager slides out from beside it.

- [p1-01] Normally, reading a file or checking status finishes in a blink, so you barely feel the wait.
- [p1-02] As a project grows, though, installing dependencies or running every test can easily take several minutes.
- [p1-03] Until now, every command had to finish before it reported back.
- [p1-04] Until that command returned, Claude couldn't start the next step, leaving you waiting too.
- [p1-05] When the next task doesn't even need that output, sitting idle is pure wasted time.

- [p1-06] At that point, the harness around the model borrows a trick from restaurants.
- [p1-07] Slow jobs cook in the back kitchen, while Claude grabs a pager and moves on to other work.

## P2 Taking a Number in the Smallest Version

> Frame: The command slip gains a checked Run in background box. Round one: Claude sends the install slip checked for background, clears the before-action permission check, leaves the install running on the laptop, and receives a bg_0001 pager back into chat as a placeholder. Round two: while the install runs, Claude reads package.json cleanly. Before round three: the install finishes, the pager buzzes, and a completion card queues into chat marked pass or fail.

- [p2-01] Try the smallest version, the one built for teaching: ask it to install dependencies and glance at a config file.
- [p2-02] The program doesn't guess which commands are slow from keywords.
- [p2-03] Claude itself has to mark the command as background before the program sends it there.
- [p2-04] The usual permission check still comes first, before anything runs, and only cleared commands go to the background.

- [p2-05] Round one: the install moves to the background and runs quietly on your computer.
- [p2-06] Without waiting for it to finish, the program hands Claude a numbered pager right away.
- [p2-07] That slow command has already sent a first reply, so Claude doesn't have to sit there waiting.

- [p2-08] Round two: while the parts are still installing, Claude has already read the config file.
- [p2-09] Without that pager, this step would have been stuck waiting.
- [p2-10] Once the background task finishes or errors out, its result enters a side queue.
- [p2-11] Round three: before asking the model again, the program drops that completion notice from the queue into the chat.
- [p2-12] That notice is how the model finds out whether the install worked or failed, so it can decide what to do next.

## P3 The Catch in the Smallest Version, and Real Claude Code

> Frame: Show the smallest version's catch first: Claude finishes up and sits idle in the center; the background install finishes and drops a notice card into the queue, yet with nobody sending a new message, the notice sits there while Claude stays asleep until the next turn. Cut to real Claude Code: you keep chatting while the install runs, a finished background task wakes a paused session right back up, Ctrl+B pushes a running command into the background, and exiting the app stops background tasks automatically.

- [p3-01] The smallest version has one obvious drawback.
- [p3-02] When the background job finishes, it won't wake an idle Claude.
- [p3-03] If you don't send a new message, that notice just sits in the queue until your next turn.

- [p3-04] The real Claude Code is much smoother.
- [p3-05] Once a command is in the background, you can keep talking to Claude, and it keeps answering.
- [p3-06] Even if the chat has gone idle, a finished background task can wake the session back up.
- [p3-07] Halfway through a command that feels slow? Tap one shortcut to push it to the background on the fly.
- [p3-08] Just keep one thing in mind: quit the program, and any background tasks stop automatically.

## P4 No More Waiting, Yet Who Calls It at Nine?

> Frame: The pager sits steady on the tray while slow tests run in the laptop background, Claude handles other work smoothly, and your pointer waits outside. Push in on the corner of the laptop screen as the clock hits 09:00: the tray stays silent, so your pointer glides back to the chat box to type run tests.

- [p4-01] Send slow work to the background: the progress bar crawls on its own, while Claude gets on with its job.

- [p4-02] Still, a pager solves only one thing: keeping things moving once work starts.
- [p4-03] If you want Claude to run tests every morning at nine, you still have to show up and tell it.

- [p4-04] This episode draws on the open-source course Learn Claude Code.
