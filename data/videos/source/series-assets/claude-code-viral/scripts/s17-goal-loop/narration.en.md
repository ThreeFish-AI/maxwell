# English narration: AI Says It's Done. Why Shouldn't You Take Its Word for It?

## P0 It Stopped, Yet It Isn't Done

> Frame: The project's login module edit wraps up. AI stops asking for tools, announces It's done, and the plug begins sliding out. Your pointer runs tests in the laptop terminal and two dark error boxes flash onto the screen. Next shot: a gate snaps onto the stop point at the end of the cord as a second Claude slides in beside it and a dark tag pops up: Goal.

- [p0-01] Here's the screen right after editing the login module: AI stopped and told you it's done.
- [p0-02] Yet run the tests, and your terminal fills with errors.
- [p0-03] Do you really have to keep asking it: are you sure it's finished?
- [p0-04] Put a goal check right before it quits. It's called a goal.

## P1 No More Tool Calls Only Means It Wants to Stop

> Frame: First show the normal exit: main Claude asks for no more tools, the cord slows, and the plug pulls straight out. Then your pointer slides in a goal card, the Harness plate pushes forward, and a gate clips onto the stop point at the end of the cord while a second Claude slides in across a clear dividing line from the worker Claude.

- [p1-01] Normally, AI's quitting rule is simple: once the model asks for no tools, the plug comes out.
- [p1-02] That works fine for quick Q and A, not for big coding jobs.
- [p1-03] The model might be halfway done and still assume it finished.

- [p1-04] Set a goal first, and the harness around the model clips a gate onto that stop point.
- [p1-05] When the worker says it's done, that doesn't count. A second Claude, looking only at the evidence, makes the call.
- [p1-06] Doing the work is one thing, checking it is another, and the model gets asked separately for each.

## P2 One Check Run in the Smallest Version

> Frame: Walk through migrating the login module with a /goal card: login tests pass, linter shows zero errors. Round one, main Claude edits code and starts pulling the plug. The second Claude at the stop gate checks recent chat messages with the power strip and terminal grayed out and locked to show it holds zero tools. Finding only an empty "tests passed" claim with no test output, it returns a missing-evidence card and plugs the cord straight back in. Main Claude runs the tests and linter cleanly, writes both outputs into chat, and only then does the checker stamp pass and let the plug pull out.

- [p2-01] The smallest version, the one built for teaching, takes on one job: migrating our project's login module.
- [p2-02] You set the goal: every login test passes, and code checks show zero errors.
- [p2-03] Round one: main Claude finishes editing, asks for no tools, and moves to pull the plug.

- [p2-04] Right at the stop gate, the checker steps in and reads recent chat messages.
- [p2-05] Watch closely: this checker holds zero tools.
- [p2-06] It can't open files itself, and it can't rerun tests for you.
- [p2-07] It trusts only real output inside the chat, so simply claiming "it passed" usually won't cut it.

- [p2-08] This time, there are no test results in the chat at all.
- [p2-09] The checker blocks the exit on the spot, spells out what proof is missing, and plugs the cord back in.
- [p2-10] Without you typing "keep going," the loop starts another round right away.
- [p2-11] Thanks to that note, main Claude knows exactly what's missing and goes back to run the tests.
- [p2-12] Only when the tests and code checks pass, and the results are in the chat, does the checker let it stop.

## P3 How to Write That Line, and Real Claude Code's Ground Rules

> Frame: Two goal cards slide onto the desk in turn. First reads "get the login right," making the checker show a question mark before it slides off. Second highlights three parts: finished state, proof, and what not to touch, reading "finish the login migration, run the login tests until they all pass, touch no other test file." Cut to real Claude Code in manual mode: even with a goal set, an unapproved test command still drops an approval card for your pointer. Next shot: after several turns without tool calls or an impossible verdict, the checker slides its card back to your pointer and halts; on the final beat, the flip counter ticks up one notch per check.

- [p3-01] Making this check truly work comes down to how you write that finish line.
- [p3-02] A good condition spells out three things.
- [p3-03] What finished looks like, how to prove it, and what not to touch along the way.
- [p3-04] Just write "get the login right," and the checker has no way to check it.
- [p3-05] Change it to: finish the login migration, run the login tests until they all pass, and don't touch any other test file.
- [p3-06] You can hear right away which one is checkable.

- [p3-07] In Claude Code itself, setting a goal doesn't change your permission mode.
- [p3-08] In manual mode, commands you haven't allowed yet still wait for your click, even running tests.
- [p3-09] Also, if it just spins its wheels, this loop stops on its own.
- [p3-10] If Claude just talks for several rounds without using a tool, or the checker rules the goal impossible, the loop stops and hands control back to you.
- [p3-11] Plus, every check runs an extra model call, billed against your usage.

## P4 The Two Jobs That Stay Yours

> Frame: Login tests and checks pass cleanly, the checker clears the exit, copy-paste and follow-up bubbles drift off-screen, and the cord turns steadily along its original loop. Dedicated beat: camera starts tight on the Claude mark in the center, then slowly pulls back until the whole gear-packed desk fills the frame and the front Harness plate lights up. Camera moves outside the rim to your pointer beside Escape, an approval card landing gently, and a crisp goal card highlighted in front, holding steady.

- [p4-01] Copy-pasting, pressing Enter, tracking progress, asking if it's done: handed off, one by one.
- [p4-02] The desk keeps filling up, but it's still the same loop turning: ask the model, run a tool, send back the result.
- [p4-03] The model is still the same model. Everything new lives outside it, inside the harness.
- [p4-04] Your safety brake, Escape, stays right beside your hand.

- [p4-05] In the end, only two jobs truly belong to you.
- [p4-06] One is giving your okay when it matters.
- [p4-07] The other is writing down what done means, in a way that can be checked.

- [p4-08] This episode draws on the open-source course Learn Claude Code.
