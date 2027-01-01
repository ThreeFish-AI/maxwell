# English narration: Don't Hand AI All Three Handbooks. Show It the Spines First

## P0 Three Thick Handbooks on the Desk

> Frame: Three thick handbooks slide onto the corner of the desk: frontend rules, database guide, and backend design. First shot stuffs all three into the start of chat, swallowing most of the window. Cut to the second shot: pull all three out, chat looks empty, and code lines get marked wrong. Next shot: a small bookshelf slides in beside the tray as a dark tag pops up: Skill.

- [p0-01] Here are three thick handbooks on the desk: frontend rules, a database guide, and backend design.
- [p0-02] Stuff all three into the start of the chat so AI follows them, and they swallow a big chunk of your window.
- [p0-03] Leave them all out, and it ignores your rules.
- [p0-04] How do you get it to open a handbook only when it needs that rule set?
- [p0-05] A handbook that only gets opened when it's needed is called a skill.

## P1 Show Only the Spines

> Frame: Counterexample first: while editing only the frontend, the other two heavy books still fly to Claude with every chat card. Next shot: a small bookshelf slides in beside the tray holding four handbooks with only their spines facing out: frontend, database, backend design, and code review. On startup, the harness scans the four spines and drops one thin directory sheet into chat while all four books stay on the shelf.

- [p1-01] Before, you either pasted your whole rule book every session or crammed it into the opening prompt.
- [p1-02] Today you're only editing the frontend, so the other two aren't needed.
- [p1-03] Yet every time you ask the model something, they tag along and waste space.

- [p1-04] To save room, the harness around the model sets up a small bookshelf.
- [p1-05] At startup, it scans every handbook sitting in that folder.
- [p1-06] It skips the full text and copies only each title and short summary.
- [p1-07] Those lines make one thin list that goes up front, while the thick books stay on the shelf.

## P2 Pulling One Book in the Smallest Version

> Frame: The tool list adds load_skill. Your pointer drops "review the project README against our guidelines" into chat. Claude looks at the opening directory, where code review highlights, then sends a load_skill slip. The program checks the title table, rejects made-up file paths, and slides only the code review handbook off the shelf into chat while the other three stay put. Flash a counterexample without the directory where Claude stalls with a question mark. Next shot: for a database task, code review slides back and the database handbook slides out.

- [p2-01] Watch how the smallest version, the one built for teaching, handles our project.
- [p2-02] You say: review the project README carefully against our guidelines.
- [p2-03] Up front there's just a four-line list: those three handbooks, plus one for code review.

- [p2-04] First, the model scans the list and spots the code review handbook, and what it's for.
- [p2-05] Without seeing that line first, it wouldn't even know the book is on the shelf.
- [p2-06] Spotting the title, it calls out for the program to pull that handbook down.
- [p2-07] It gives a title, and the program looks it up in the title table, instead of rummaging through your disk.
- [p2-08] The full handbook travels along the cord into the conversation, and the model reviews the file against it, rule by rule.
- [p2-09] As for the three unrelated handbooks, not a single page gets opened.

- [p2-10] What if you edit the database tomorrow?
- [p2-11] The model checks that same list and pulls the database handbook on its own.
- [p2-12] Different job, different book, and none of them crowd each other.

## P3 Sloppy Spines Pull the Wrong Book

> Frame: First, in the real Claude Code window, your pointer types /code-review or /batch and the matching handbook slides off the shelf. Next shot zooms in on two handbooks with vague, overlapping summaries; Claude reaches between them and pulls the wrong one. Then a release-deploy handbook gets a tag reading Manual call only, hiding its spine summary from the opening directory.

- [p3-01] Switch to the real Claude Code, and this bookshelf gets even handier.
- [p3-02] Besides letting it pick by summary, you can call for a handbook yourself: type a slash, then its name.
- [p3-03] It even ships with built-in handbooks, like code review and batch edits, ready out of the box.

- [p3-04] This bookshelf is handy, but badly written spines can easily cause trouble.
- [p3-05] If a summary is vague, or two of them overlap, the model pulls the wrong book.
- [p3-06] Worse, it might skip pulling the right one altogether.
- [p3-07] For something risky, like shipping a release, it's best to turn off auto-pick, so that handbook only comes out when you ask for it.
- [p3-08] That way even its spine stays out of the conversation, which saves room and keeps Claude from running it unasked.

## P4 Pack Light, and It Still Fills Up

> Frame: The bookshelf stands neatly beside the tray with three spines facing out while your pointer waits outside. Push in on the chat window: loaded handbooks stay in chat alongside file reads and test logs until text hits the ceiling and a dark block rejects the request.

- [p4-01] Show only the spines up front, open pages when needed, and those three thick books stay put.
- [p4-02] Once pulled in, though, a handbook stays in this chat and rides along on every round.

- [p4-03] But no matter how lightly you pack, a long enough chat will fill the window sooner or later.
- [p4-04] Once text hits the ceiling, requests get rejected, and this window is officially out of room.

- [p4-05] This episode draws on the open-source course Learn Claude Code.
