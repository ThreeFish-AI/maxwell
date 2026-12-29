# English narration: Your AI Writes Code. So Why Are You Still Pressing Enter? (v4, aligned with the main script)

> Format: `- [sentence id] spoken text`, one sentence per line. Ids, order, and act membership match `narration.md` one to one; that file is the single source of truth. `>` lines are stage notes and are not voiced.

## P0 The Enter Key

> Frame: close-up. A command scrolls into a chat window and the cursor stops at the end of the line. An Enter key sits under a terminal. A figure reaches out and carries the command into the terminal: copy, paste, press Enter, then the output goes back into the window, one round trip. At p0-03 a golden loop lights up from off-screen.

- [p0-01] This is the most tedious step of coding with AI: it hands you a command, and you copy, paste, press Enter, then paste the output back.
- [p0-02] You ask it to list the Python files in this directory, it hands you a command, and stops.
- [p0-03] The thing pressing Enter for it is thirty-odd lines of code outside the AI.

## P1 The Model Has No Hands

> Frame: close-up to medium shot. The model box emits a text card (the file-finding command from the opening), which drifts over and stops in front of a terminal; a figure carries it into the terminal, presses Enter, watches the result, and carries the result back to the model. During the first half of p1-01 the golden loop lit at p0-03 retreats to the edge of the frame and fades.

- [p1-01] Those thirty-odd lines can wait. You might assume the model inside an AI assistant acts on its own.
- [p1-02] The model can indeed write a correct command.
- [p1-03] But a command is only text. The model writes it and stops, and never runs it itself.

- [p1-04] When no one takes over, you are the one running the command.
- [p1-05] You run that command from the opening yourself, watch the result, paste it back, then run the next one.
- [p1-06] On every round trip, you are the middleman.
- [p1-07] The model only decides what to do next.
- [p1-08] Running commands and watching the results is all on you.

- [p1-09] So the model has no hands. It only outputs text.
- [p1-10] Then what if a program took over that round trip and kept repeating it?

## P2 The Loop and Its Signals

> Frame: wide shot. The diagram is assembled after the source page's own figure: the conversation on the left, the model in the middle, a golden diamond below the model, the exit on the right.
> Caption: messages · while True · tool_use · tool_result

- [p2-01] That is what an agent is.
- [p2-02] The core is simple: one loop, plus two signals.

- [p2-03] On the first turn, your question goes into the conversation.
- [p2-04] The conversation is everything you and the model have said so far.
- [p2-05] The program takes that conversation to the model.

- [p2-06] Sometimes the model's reply carries a tool call, meaning: please run this command for me.
- [p2-07] When the program sees a call, it runs the command for the model and puts the result back into the conversation.
- [p2-08] Then it asks again, with the longer conversation.
- [p2-09] If the reply has no call, the loop exits.

- [p2-10] A call keeps it going. No call means stop.
- [p2-11] Those are the two signals.
- [p2-12] The loop only takes over running commands and watching results. Deciding still belongs to the model.
- [p2-13] Those thirty-odd lines from the opening are exactly this loop.

> Frame: the same diagram goes around twice. On the first turn the data travels the loop once: the request drops into the conversation, goes to the model, the diamond reads "call present", execution follows, and three file names return to the conversation along the dashed line. On the second turn it takes the exit on the right, and the loop freezes. Each turn's reply leaves a card at the edge of the frame, and P3 brings them back. Pair p2-12 with the teaching loop, not with multiple tools or a real product. The find command in the caption is this episode's own construction and must not be labeled as a quote from the source page.
> Caption: find . -name "*.py"

- [p2-14] Let's walk through "list the Python files in this directory."
- [p2-15] That request goes into the conversation, and the program takes it to the model.
- [p2-16] The model's reply carries a tool call: a file-finding command.
- [p2-17] The program checks the signal: there is a call, so the loop goes on.
- [p2-18] It runs the command on the model's behalf and finds three files.
- [p2-19] The program puts the three file names back into the conversation and asks again.

- [p2-20] On turn two the model's reply is plain text, with no call.
- [p2-21] The program checks the signal: no call, so it exits.
- [p2-22] You say just one sentence, and the loop runs every round trip.
- [p2-23] But how does the program tell whether a reply carries a call?

## P3 When to Stop

> Frame: cut to a close-up of the diamond, where two wordings appear in turn, one for the website version and one for the newer repository version. At p3-03 bring back the two reply cards from the walkthrough. At p3-07 and p3-08 a review card appears, saying that someone has reviewed the code and giving the finding in full, including "in a stream" and "may". From p3-09 the two paths sit side by side and the same input travels each of them: on the content path the call block lands, on the marker path the exit lights up early and the call block drops away. From p3-13 switch to the toy experiment's own picture, two counters, and do not reuse the diamond.
> Caption: stop_reason · tool_use

- [p3-01] Those thirty-odd lines of code actually come in two versions.
- [p3-02] The website version watches a stop marker, which comes at the end of each reply from the model.
- [p3-03] Take the two turns we just saw: a marker that says "use a tool" keeps the loop going, and one that says "done" makes it exit.
- [p3-04] The newer version in the code repository watches the content instead: a call keeps it going, no call means stop.

- [p3-05] So when does the marker let you down?
- [p3-06] A streamed reply arrives one piece at a time.

- [p3-07] Someone has reviewed the code of the real product, Claude Code.
- [p3-08] That review found that in a stream, the stop marker may arrive later than the tool call.

- [p3-09] Suppose one turn looks like this: the call has arrived, but the marker still says the model is done.
- [p3-10] Watching only the marker, the loop exits right away, and that call is silently dropped.
- [p3-11] Watching the content, the loop spots the call and runs it as usual.
- [p3-12] The code on the website is not streamed, so its stop marker never arrives late.

> Caption: toy experiment turns 8/10 · executed 7→5

- [p3-13] A toy experiment tried both, marker-only and content-only, with a model that follows a script.
- [p3-14] The marker-only loop stopped eight turns into the script.
- [p3-15] Two of the tool runs it should have made never happened.

## P4 Closing

> Frame: pull back to the wide shot and return to the chat window and the Enter key from the opening; the loop freezes. At p4-04 flash the review card from p3-07 again; at p4-05 show a temporary directory.

- [p4-01] Back to the AI from the opening: it still cannot press Enter.
- [p4-02] The model does the thinking, the loop lends the hands, and together they are an agent.

- [p4-03] What we covered is the teaching version: one tool, and no real permission system.
- [p4-04] That review also says that in a real product, everything added to this loop is protection.
- [p4-05] If you want to run it yourself, pick a temporary directory you would not mind losing.

> Frame: closing source card. The source name, the repository address and the licence note land one after another with the narration, then the act fades to black.

- [p4-06] This episode draws on the open-source course Learn Claude Code.
