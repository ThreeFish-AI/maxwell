# English narration: Stop Winging Fixed Steps. A Run Sheet Picks Up Where It Left Off

## P0 Don't Wing a Fixed Review

> Frame: Before launch, a two-stage review checklist slides onto the desk: audit for issues, then verify each finding. First shot shows ad-hoc chat skipping a step and resetting from scratch after disconnecting. Second shot slides a boxy cream run sheet reader inside the tray rim as a gridded run sheet glides into its slot and a dark tag pops up: Workflow.

- [p0-01] Here's a pre-launch review checklist: hunt for bugs first, then verify every finding one by one.
- [p0-02] Plenty of people assume letting AI wing it turn by turn in chat is good enough.
- [p0-03] But with fixed steps, chatting lets things slip, and one dropped connection sends you back to the start.
- [p0-04] How do you get AI to follow the list to the end, and pick up again if it gets cut off?
- [p0-05] Write those fixed steps onto a run sheet. It's called a workflow.

## P1 The Run Sheet Picks the Next Step

> Frame: First show the regular loop where Claude reads each output before choosing the next move. Cut to the run sheet reader parked inside the tray rim as Workflow joins the tool list: feed a gridded sheet into the reader, several boxes light up in parallel inside, and messy intermediate cards stay tucked inside the reader so main chat stays clean.

- [p1-01] Normally, AI goes one step at a time: check the last result, then decide the next move.
- [p1-02] For exploring code or hunting bugs, that flexibility works great.
- [p1-03] For a job like code review, though, the exact order is settled before you even start.

- [p1-04] So the harness around the model gets one more machine: a run sheet reader.
- [p1-05] The main loop stays the same, adding just one entry to the tool list: launch a run sheet.
- [p1-06] Feed the sheet in, and it decides what comes next, so the model doesn't have to improvise.
- [p1-07] All the messy in-between results stay inside the reader, so they don't clog up your main chat.

## P2 Pulling the Plug in the Smallest Version

> Frame: Launch changes for the small project sit on the desk. The review-changes run sheet enters the reader, waking several Claudes in parallel to run two stages per angle: Audit finds suspects, passing them to Verify, with a quick counterexample pausing if Audit outputs nothing. Each finished Claude marks an ink check in the disk log on the laptop. Suddenly the plug yanks out mid-run; plug it back in with the previous run ID, and the reader scans the log, skipping finished boxes with saved results, restarting unfinished ones, and returning only confirmed bugs to main chat.

- [p2-01] Look at the smallest version, the one built for teaching: a human writes the review run sheet up front, and the model starts it by name.
- [p2-02] Feed that sheet into the reader, and several Claudes wake at once to audit the code from different angles.

- [p2-03] Every angle has two boxes: the first flags suspected bugs, and the second checks them one by one to see what's real.
- [p2-04] Without that list from box one, box two has nothing to verify.
- [p2-05] Better yet, the instant each Claude finishes, the reader logs its result to disk.

- [p2-06] What if the power goes out halfway through?
- [p2-07] Without a log, restarting sends you straight back to box one.
- [p2-08] Plug it back in, give it the number from the last run, and it picks up from there.
- [p2-09] The reader checks its log and reuses saved results for the finished boxes, so no usage gets burned twice.
- [p2-10] Whatever was still running starts over, finishes up, and moves down the line.
- [p2-11] Once the whole sheet finishes, only confirmed real issues go back into your main chat.

## P3 Real Claude Code Workflows, and Three Limits

> Frame: Cut to real Claude Code: your pointer explicitly asks to run it as a workflow, Claude writes the run sheet itself, asks confirmation depending on your permission mode, moves it to the background, and saves it as a reusable command. Then show three limits: mid-run input bounces off the reader and editing a step reruns from there onward; the flip counter ticks quickly across parallel Claudes; closing chat pauses the run until you return to the original chat to resume, while a new window starts over.

- [p3-01] Move to Claude Code itself, and this feels much smoother, though it works a bit differently.
- [p3-02] You don't write the run sheet by hand here.
- [p3-03] Just ask to run it as a workflow, and Claude writes the sheet itself and runs it in the background.
- [p3-04] Whether it asks before starting depends on your permission mode, and once it works well, you can save it as a command.

- [p3-05] It has three limits too.
- [p3-06] First, you can't chime in mid-run. To tweak a step, stop it first, and everything from that step onward reruns.
- [p3-07] Second, spawning lots of Claudes at once can burn noticeably more usage than one regular chat.
- [p3-08] Third, if you close the window, it won't resume by itself. Go back to that chat and ask Claude to continue. A new window starts over.

## P4 The Steps Finished, Yet Is It Really Done?

> Frame: The run sheet reader returns clean review results while your pointer rests outside the tray. Cut to the project's login module: Claude finishes its last edit, stops, and announces It's done; your pointer runs the login tests on the laptop, and two error boxes pop straight onto the screen.

- [p4-01] Put fixed steps on a run sheet, and you don't have to watch each box or worry about starting over.
- [p4-02] A run sheet locks down the steps, not whether the final result meets your bar.

- [p4-03] Review finished, Claude moves on to the login module, stops, and tells you: it's done.
- [p4-04] Just because it says it's done, does it actually match what you asked for?
- [p4-05] You run the tests, and the screen fills with errors.

- [p4-06] This episode draws on the open-source course Learn Claude Code.
