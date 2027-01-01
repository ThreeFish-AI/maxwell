# English narration: The Command Line Does It All. Why Give Claude Code Dedicated Tools?

## P0 Two Slips

> Frame: The small project folder sits on the desk, holding hello.py and a README.md. Push in on the first slip: a tangled sed command packed with quotes and slashes, with hello.py buried at the very end, while your pointer scans all the way down to find it. The first slip slides away and the second slides in, with three clean lines: path, old_text, new_text.

- [p0-01] Here are two slips of paper Claude might hand you to change the same word.
- [p0-02] The first is a command packed with quotes and slashes.
- [p0-03] The filename is buried at the very end, and it takes forever to find.
- [p0-04] The second has three clean lines: file, old text, new text.
- [p0-05] The command line can already do anything. So why give Claude Code dedicated tools?

## P1 One Tangled Command, Two Headaches

> Frame: Only a single bash plug sits on the tray. Every time the model wants to read a doc or edit a line, it twists that thought into long cat and sed strings. A command missing one quote hits an error in the terminal, bounces back to the conversation, ticks the flip counter up by one, and forces another try. Cut to the cord: a gray block hides the whole command while your pointer waits outside the tray, then swaps to an edit_file slip with the filename and old and new text highlighted.

- [p1-01] With just the command line, it really can read, write, and edit files.
- [p1-02] But the model has to turn every little job into a command first.
- [p1-03] To read a file, it has to piece together a command. To change a line, it has to wrestle with a string of find-and-replace symbols.
- [p1-04] Drop one quote mark, and the command fails.
- [p1-05] The error goes back into the conversation, so the model can try again on its own. But that trip was wasted.

- [p1-06] A failed command is no big deal. The ones left guessing are you, and the harness around the model.
- [p1-07] You get handed one long command, and you can't tell what it's about to touch. So you can't relax.
- [p1-08] The harness can't read it clearly either.
- [p1-09] To the harness, reading a file and deleting one look the same: one long string of text.
- [p1-10] Dedicated tools don't give the model any new powers.
- [p1-11] They change how it talks: what it's doing and which file it touches, laid out plainly.

## P2 One Power Strip, Same Loop

> Frame: Push in on the end of the cord, unplug the direct terminal plug, and snap on a five-outlet power strip. The tool list grows from one line to five as five plugs slide into the strip one by one. Highlight the lookup line printed on the cord, then show one new row added to the tool list and one to the lookup table while pulling back to the unchanged cord.

- [p2-01] Ask the model, run a tool, send back the result. Does that loop need a rewrite?
- [p2-02] Not at all.
- [p2-03] Just snap a five-outlet power strip onto the end of the cord.
- [p2-04] The smallest version, the one built for teaching, adds four dedicated tools beside the command line.
- [p2-05] Read, write, edit, and find files: one outlet each.

- [p2-06] Inside the loop, one line changes. Instead of running commands directly, it looks up the tool by name.
- [p2-07] From here on, adding a new tool takes two steps.
- [p2-08] First, add an entry to the tool list so the model knows it exists.
- [p2-09] Second, add a row to the lookup table, matching the tool's name to the code that does the work.
- [p2-10] The loop stays as it is. You just plug in one more tool.

## P3 A Quick Run on the Project

> Frame: Your pointer sends "switch the greeting to Chinese, and make a test file" into the chat window. Claude runs glob to list the scripts, then read_file on hello.py with Hello, World! highlighted. Next, edit_file swaps that exact highlighted text while write_file creates test.py in the same round. Cut to the real Claude Code toolbox with dark tags popping up for web search and asking you questions, then push in on an edit slip bouncing back when the old text matches twice.

- [p3-01] Let's try this on our small project.
- [p3-02] You say: switch the greeting to Chinese, and make a test file.
- [p3-03] First, it uses the file finder to scan the folder and spot the Python file.
- [p3-04] Next, it opens the main file and sees Hello World inside.

- [p3-05] Notice it didn't jump straight to editing. It read the file first.
- [p3-06] The edit tool has to match the original text exactly. Without reading first, the model can only guess, and a wrong guess won't go through.
- [p3-07] Once it sees the exact line, it sends an edit slip and swaps the text cleanly.
- [p3-08] In the same round, it sends a write slip to create the test file too.
- [p3-09] Both slips run in order, the results go back to the chat, and it's done.

- [p3-10] In the real Claude Code, the toolbox is much bigger.
- [p3-11] Beyond reading, writing, editing, and finding files, it can look things up online, and stop to ask you when it isn't sure.
- [p3-12] Its edit tool is stricter too. If the old text appears twice and the slip doesn't say which one, it won't touch either.

## P4 Handy Tools, One Open Outlet

> Frame: A dark dashed border labeled Current folder wraps the first four outlets on the power strip, bouncing back any path that reaches outside. Pan to the fifth outlet, the command line, sitting completely open with no border as a delete command pokes out toward the laptop. Only a dashed outline marks the approval card slot, while your pointer waits outside the tray.

- [p4-01] Now the tools are handy, and every slip is clear at a glance.
- [p4-02] The smallest version even puts guardrails around those four file tools.
- [p4-03] Point a path outside the current folder, and it gets blocked on the spot.

- [p4-04] But that fifth outlet on the end, the command line, is still wide open.
- [p4-05] File tools stay inside the folder, while the command line can reach your whole computer.
- [p4-06] The easier the work gets, the more you need a guard at the gate before anything runs.

- [p4-07] This episode draws on the open-source course Learn Claude Code.
