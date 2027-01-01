# English narration: Card Two Won't Budge Until Card One Is Stamped: How AI Runs Big Jobs

## P0 A Paper Checklist Can't Stop Jumping Ahead

> Frame: The project is ready for a backend service. A paper checklist sticks beside chat with four lines: database tables, backend service, docs, and tests. Claude's arrow skips line one and points straight at backend service while the paper does nothing; then the window closes and the checklist vanishes. Next shot: four stiff task cards tied with black strings slide onto the desk from the right.

- [p0-01] Here's a paper checklist taped beside the chat window, listing four steps from top to bottom.
- [p0-02] Build the database tables, write the service, write the docs, and add tests.
- [p0-03] Before the tables even exist, AI jumps ahead to writing the service. The paper can't stop it, and closing the window wipes the list clean.
- [p0-04] How do you make AI respect the order and keep progress after a reboot?
- [p0-05] Swap paper for task cards on disk, tied together with string.

## P1 One File Per Card, Strings Lock the Order

> Frame: The paper checklist exits as four stiff task cards slide beside the tray, each linked to its own file on disk. Four fields highlight on one card: what to do, status, who owns it, and what blocks it. Overhead view shows backend service and docs tied behind database tables, and tests tied behind backend service; unclaimed cards leave the owner field blank until Claude claims one and fills in Claude.

- [p1-01] In the smallest version, the one built for teaching, the harness around the model swaps that flimsy paper for stiff cards.
- [p1-02] Every task card saves as its own file on disk.
- [p1-03] Each card tracks four things: what to do, current status, who's doing it, and what blocks it.

- [p1-04] The real trick is the string between cards.
- [p1-05] Until the earlier card gets stamped done, the string holds the next card tight.
- [p1-06] Telling AI to go in order won't keep it from skipping ahead. The string is built into the code, so a tied card can't be claimed.
- [p1-07] Whoever claims a card gets written in as its owner. Right now there's only one Claude, so every claimed card gets that name.

## P2 Pulling Cards in the Smallest Version

> Frame: Push in on the four tied cards. Claude tries to claim backend service first; the black string snaps tight and yanks the card back, tagged Blocked by tables. So it claims untied database tables instead, writing Claude in the owner field and flipping status to in progress. When done, Claude stamps Done in black ink, releasing both strings to backend service and docs; once backend service gets stamped too, tests finally breaks free. Next shot: laptop closes and reopens with a blank chat, yet all four cards slide back off disk with their ink stamps intact.

- [p2-01] Take those same four backend steps and watch how the smallest version sets their order.
- [p2-02] The backend service and the docs are both tied behind the database tables.
- [p2-03] The tests are tied behind the backend service.

- [p2-04] Now Claude tries to grab the backend service card first.
- [p2-05] The string pulls tight, and the card won't budge.
- [p2-06] Because the database card isn't stamped yet, the program refuses the claim.
- [p2-07] So Claude plays by the rules and grabs the untied database card first.

- [p2-08] Once the tables are built, Claude stamps that card done itself.
- [p2-09] The moment the stamp lands, both strings behind it go slack, and the service and the docs unlock right away.
- [p2-10] The test card doesn't break free until the backend service is done and stamped too.
- [p2-11] What if you shut down your computer halfway through, then open a blank window tomorrow?
- [p2-12] Every card is still on disk, stamped or waiting, so Claude can read them and pick right up where it left off.

## P3 Task Cards in Real Claude Code, and Limits

> Frame: Cut to the real Claude Code window: press Ctrl+T to reveal a stack of task cards below, still untouched even after chat compacts into a summary. Next shot shows two windows with separate stacks joining the same stack only after pointing to one shared task folder. Then show two limits: two claim slips colliding on one card with a question mark, and on a newer model, task tools folded gray until your pointer switches them on.

- [p3-01] In the real Claude Code, turn on the task tools, and you get a stack of task cards like this built right in.
- [p3-02] Even when a long chat gets compacted into a summary, that stack stays put and your progress is safe.
- [p3-03] Each window gets its own stack. To share one across windows, point them to the same task folder.

- [p3-04] The smallest version only handles one Claude claiming cards in order.
- [p3-05] If several AIs grab the same card at once, it can't sort that out yet.
- [p3-06] In Claude Code itself, not every model carries these tools by default either.
- [p3-07] Newer models track multi-step work on their own, so the tools stay off unless you opt in.

## P4 Order Is Solved, Slow Commands Still Stall Everything

> Frame: All four tied task cards line up neatly on the desk while your pointer sits outside the tray. Next shot: docs is already free to claim, yet a multi-minute command starts crawling on the laptop terminal, freezing the black arrow in front of the laptop while the ready docs card sits idle beside it.

- [p4-01] Cards live on disk, and strings enforce the order.
- [p4-02] One glance at the desk tells you where things stand and which card comes next.
- [p4-03] The cards and strings make sure each step waits its turn.

- [p4-04] Yet a brand-new bottleneck shows up right away.
- [p4-05] When it hits a slow command that takes several minutes, AI just stops there and waits.
- [p4-06] The docs card is right there, unlocked and ready to go, and it just sits idle.

- [p4-07] This episode draws on the open-source course Learn Claude Code.
