# English narration: Your AI Writes Code. So Why Are You Still Pressing Enter? (v5, aligned with the main script)

> Format: `- [sentence id] spoken text`, one sentence per line. Ids, order, and act membership match `narration.md` one to one; that file is the single source of truth. `>` lines are stage notes and are not voiced.
> Terms follow the official glossary: agentic harness, agentic loop, tool call, permission.
> Checked against the sources twice: once by the writer, then sentence by sentence by someone who did not write it (2027-01-01). Three sentences changed in both languages: p3-13, p4-04, p4-06. Details are in planning.md, section 7.

## P0 Enter Key

> Frame: Close-up of the Enter key. Your pointer drags the command into the terminal, presses the key, and drags the result back to the chat window. When Claude Code is named, a tray with a low rim slides in and carries everything on it, with you outside the rim. The Claude mark never changes.

- [p0-01] This is the most tedious step of coding with AI: it hands you a command, and you copy, paste, press Enter, then paste the output back.
- [p0-02] With <Claude|K L AO1 D> Code, you say one sentence, and all that back and forth is off your hands.
- [p0-03] The model is still the <Claude|K L AO1 D> from the chat window. So why can it now finish the job by itself?
- [p0-04] The difference is everything around the model. It's called the harness.

## P1 The Model Alone

> Frame: The tray is gone. Only the chat window and the laptop are left. The model replies with ls and stops. You drag the command over, press Enter, and drag the result back, twice. The counter reads 2.

- [p1-01] Let's take that away first, and see how the model does on its own.
- [p1-02] You say: see what's in this folder, then run the program inside.
- [p1-03] It replies with one command, then stops.
- [p1-04] The command is right. But on its own, the model can only respond with text. It can't run the command, or see the result.

- [p1-05] So it falls to you: run it in your terminal, then paste the result back.
- [p1-06] It has to see that there's a Python file before it can write the next command: run it.
- [p1-07] You run that one too, and paste again.
- [p1-08] On every round trip, you are the middleman.

## P2 Everything Around It

> Frame: The plug goes in, the cord closes into a loop, and the tray slides in with Claude standing in the center. One push-in for each of the four jobs: the conversation, the terminal, the approval card, the arrows on the cord. Pull back to the whole tray, and hang the Harness plate on its front rim.

- [p2-01] Now, let a program be the middleman.
- [p2-02] <Claude|K L AO1 D> goes in the center. It's the model, and all it does is reason and decide.
- [p2-03] Everything around it handles four things.

- [p2-04] First, what it gets to see: your messages, and the results that come back.
- [p2-05] Second, what it can touch: your files, and your terminal.
- [p2-06] Third, what it can do without asking, and what needs your okay first.
- [p2-07] Fourth, when to keep going, and when to stop.

- [p2-08] Put those four together, and you have a harness.
- [p2-09] <Claude|K L AO1 D> Code is a harness, and <Claude|K L AO1 D> is the model inside it.
- [p2-10] It takes both to make an agent that gets work done.
- [p2-11] It's still the same model. But now it can see, it can act, and it can be kept in check.

## P3 The Loop at the Core

> Frame: The approval card is put away. The camera follows the cord, which has the code of the loop printed on it. Three times around: the whole conversation goes to Claude as one card, a command comes back, the Enter key goes down by itself, and the result flies back into the conversation. The third time, only a sentence comes back, and the arrows stop. The act ends on the smallest version: an open box labeled Temporary folder, with the important files standing outside it. You drag out a backup copy, and then a cord grows out of the box and reaches the files outside.

- [p3-01] At the core of all this is the agentic loop. Thirty-odd lines of code are enough.
- [p3-02] Same request as before. Watch how it goes around.

- [p3-03] First time around, the program hands the model the whole conversation, plus a list of the tools it can use.
- [p3-04] It doesn't know what's in the folder yet, so it replies with a tool call: please run this command for me.
- [p3-05] The program presses Enter for you, waits for the command to finish, and adds the result to the conversation.

- [p3-06] Second time around, the conversation is longer. It's still handed over in full, because the model doesn't remember the last round.
- [p3-07] Now it sees the Python file, and asks to run it.
- [p3-08] Without that result, it wouldn't even know which file to run.
- [p3-09] The program presses Enter again, and Hello World appears on the screen.

- [p3-10] Third time around, the model asks for no tools. It just tells you: it works.
- [p3-11] The program has one rule: if there's a tool call, keep going. If not, stop.

- [p3-12] This is the smallest version: one tool, no asking you first, and only a few obviously dangerous commands blocked.
- [p3-13] To try it yourself, use a temporary folder and back up anything important, because it can still reach files outside that folder.

## P4 Your New Role

> Frame: The cord stays as it is, and new things are added to the tray. Your pointer sits outside the rim: it watches, walks away, and comes back to add a line. Then one shot for each thing left in your hands: the approval card, which comes down only after you switch What matters from Auto to Ask first, and where you press Allow; and the Esc key, where you press once and the arrows stop. Closing source card.

- [p4-01] Want it to do more? Leave the loop as it is, and build around it.
- [p4-02] A few more tools, a few more permission checks, and some memory.
- [p4-03] This craft is called harness engineering.
- [p4-04] Only a few companies train models like <Claude|K L AO1 D>. When most people build an agent, what they build is the harness.

- [p4-05] And you? You don't press Enter anymore. You can watch, step away, or jump in at any time.
- [p4-06] Two things stay in your hands. One is your approval: for anything that matters, set it to ask you first.
- [p4-07] The other is Escape: if it goes off track, press once to stop it, then steer it in a new direction.

- [p4-08] This episode draws on the open-source course Learn <Claude|K L AO1 D> Code.
