# English narration: Tests Run Themselves at Nine Every Morning: Give AI an Alarm Clock

## P0 An Alarm Clock That Only Wakes You

> Frame: An unwired cream alarm clock beside the desk rings at 09:00. Your pointer slides in from off-screen, opens the project chat, and types run tests by hand. Next shot: the alarm clock slides up to the tray rim as a thin black cord plugs straight into the chat window.

- [p0-01] Here's an alarm clock going off at nine in the morning. It doesn't wake AI. It just gets you up to type one line.
- [p0-02] Want AI to run tests every morning at nine? At nine, you still have to type it yourself.
- [p0-03] Checking status every half hour is the exact same story.
- [p0-04] How do you get AI to speak up and get to work on its own, right on time?
- [p0-05] Plug an alarm clock right into the chat window.

## P1 The Clock Watches Time, Not the Model

> Frame: Five schedule slots light up on the alarm clock face with 0 9 * * * and a run tests slip underneath. Claude sits completely idle while the Harness plate pushes forward and the clock's second hand ticks steadily on its own.

- [p1-01] The model itself has zero sense of time. Unless you speak, it never wakes up on its own.
- [p1-02] In the smallest version, the one built for teaching, the harness around the model puts an alarm clock beside the window.
- [p1-03] The tool list adds three tools: set an alarm, list alarms, and cancel an alarm.

- [p1-04] All you say is: run tests every morning at nine.
- [p1-05] First, the clock checks that the time makes sense. If an alarm is meant to last, it gets saved to disk.
- [p1-06] After that, the clock checks the time every second by itself, so Claude doesn't have to remember.

## P2 Queue Up on Time, Speak When Chat Clears

> Frame: The clock hits 09:00 while you're mid-conversation with Claude. The alarm drops a Scheduled run tests slip into a side queue instead of barging in. The moment your current turn wraps up, the slip slides into chat and kicks off tests cleanly. Next, a delete command pops up during that nine-o'clock turn: no approval card even drops down, and the check bounces the command back with an ink cross.

- [p2-01] Watch the smallest version handle one job: run tests every morning at nine.
- [p2-02] The second it hits nine, the alarm drops a note into a small queue beside the window: run tests.
- [p2-03] Why doesn't it shove the note straight into the window?

- [p2-04] What if, at nine sharp, you're talking to Claude about something else? Two messages going in at once would collide.
- [p2-05] So the note waits in line beside the window, and doesn't cut in until you're done.
- [p2-06] The instant that turn ends, the note slides into the window, and Claude gets to work.
- [p2-07] Recurring jobs wait for the next run, while one-off reminders delete themselves once done.

- [p2-08] Still, what if a scheduled turn hits a risky action that normally needs your okay?
- [p2-09] In the smallest version, even if you're sitting right at your desk, no approval card pops up.
- [p2-10] Anything requiring your click gets rejected on the spot, so that action simply doesn't run.
- [p2-11] It won't skip approval, or click Allow behind your back.

## P3 Shut Down and It Stops, Desktop and Cloud Take Over

> Frame: The laptop lid closes and the window shuts; the local alarm clock's second hand snaps still. Time passes ten and the window reopens: saved job definitions remain, yet the missed nine-o'clock slot grays out without catching up. Cut to real Claude Code's /loop expiring after thirty days, then a desktop scheduled task running with chat closed while the laptop stays on, and finally a cloud task running after the laptop lid shuts.

- [p3-01] A local alarm clock has two hard limits.
- [p3-02] First, close the window or quit the program, and the clock stops ticking.
- [p3-03] Second, if it was off at nine, restarting won't make up the missed run. It just waits for the next nine o'clock.

- [p3-04] Claude Code itself comes with scheduled loops right inside a session.
- [p3-05] You can set a fixed interval, or let Claude pick how long to wait before checking again.
- [p3-06] Even so, it fires only while your session stays open and idle, and recurring tasks expire after thirty days.
- [p3-07] Want it running on your machine even with the chat closed? Switch to a desktop scheduled task.
- [p3-08] Want it working overnight with your laptop shut? Hand it off to the cloud.

## P4 Awake on Time, Yet Still Just One Claude

> Frame: At nine sharp the alarm rings, chat runs tests automatically and passes cleanly, while your pointer rests outside the tray. Pull back as three big backend overhaul slabs roll onto the desk for config, login, and tests, leaving one lone Claude bouncing between them clearly overwhelmed.

- [p4-01] Wire up this alarm clock, and at nine in the morning it wakes Claude for you.
- [p4-02] The job gets in line on time, and the moment Claude is free, the tests run.

- [p4-03] Still, only a single Claude wakes up to do the work.
- [p4-04] Right now our backend needs a full overhaul, with config, login, and tests all moving at once.
- [p4-05] One Claude grinding through them in order is slow and can easily flood the window. How do you get a team to split the work?

- [p4-06] This episode draws on the open-source course Learn Claude Code.
