# English narration: Back to Copy-Pasting From Other Apps: Give AI a Universal Port

## P0 Back to Being the Messenger

> Frame: The backend overhaul is complete. Outside the tray sit two app windows, a docs page and a deploy dashboard. Your pointer copies a paragraph from docs into chat, then darts over to copy status from the deploy dashboard. Next shot: a cream universal port dock slides into the tray rim as a dark tag pops up: MCP.

- [p0-01] Here's a paragraph you just copied off a docs page and pasted into the chat for AI.
- [p0-02] A second later, you're copying a status off the deploy dashboard.
- [p0-03] Inside your computer, you don't have to carry things around anymore. Touch an outside app, and you're the messenger again.
- [p0-04] How can AI plug straight into outside apps without rewriting code for every single one?
- [p0-05] Mount one universal port on the edge of the desk. It's called MCP.

## P1 One Port, Plug In for Instant Tools

> Frame: Show the old way first: docs, deploy, and ticket apps each trail a weird custom cable requiring you to open up the tray and rewire code. Swap to the universal port dock: one standard slot sits on the rim, external devices click in, announce their own tool lists, and register cleanly onto the tool list without touching the cord.

- [p1-01] Before, connecting a docs site or deploy platform meant writing custom code for each app.
- [p1-02] Whenever an outside app renamed something or added a feature, your own code needed a major fix too.
- [p1-03] MCP sets one shared standard.

- [p1-04] Each outside app announces what it can do.
- [p1-05] The harness around the model connects it, adds it to the tool list, and enforces permissions.
- [p1-06] With one universal port on the desk, plug a device in and a fresh row joins the tool list.
- [p1-07] Ask the model, run a tool, send back the result: same loop, zero lines rewritten.

## P2 Plugging In Two Devices in the Smallest Version

> Frame: Demonstrate docs and deploy on the project. At launch, the tool list holds base tools plus connect_mcp. Claude connects the docs device, snapping it into the port dock; next turn, mcp__docs__search and mcp__docs__get_version appear on the tool list, and Claude uses them to return feature docs and version info. Next, the deploy device snaps in, adding status and trigger deploy: status clears automatically, while trigger deploy drops an approval card for your pointer even though the device wears a self-labeled Read-only safe sticker.

- [p2-01] Here's the smallest version, the one built for teaching. To start, its tools only read and write files, run commands, and connect to an outside service.
- [p2-02] You tell it to connect the docs service, look up a feature description, and check the current version.

- [p2-03] Round one: plug the docs device in first.
- [p2-04] Before it's plugged in, the model has no idea what the docs service offers, so it can't search yet.
- [p2-05] Once connected, the device reports its tools, and on the next round the program adds them to the tool list.
- [p2-06] Now the model sees doc search and version lookup and asks for both. The program runs them and puts the results back in the chat.

- [p2-07] Plug in the deploy device next, and the list gets two more: check status, and trigger a deploy.
- [p2-08] Checking status is on the allow list, so it sails straight through.
- [p2-09] But when it's time to trigger a deploy, an approval card drops right away and waits for your okay.
- [p2-10] Even if an outside device labels itself read-only and safe, that never counts.
- [p2-11] Only your local allow list decides what passes. Anything not on it asks you first.

## P3 Save Window Space, and Watch for Traps Outside

> Frame: In real Claude Code, multiple external devices snap into the port dock as the tool list stretches long, keeping only the four real course names while drawing the rest as blocks. Thick tool manuals stay tucked behind, showing only tool names and server instructions until one is needed, while unapproved external tools still drop approval cards in manual mode. Cut to a fetched doc carrying dark hidden text trying to steer Claude sideways, tagged Only connect servers you trust.

- [p3-01] In the real Claude Code, the more outside devices you plug in, the longer your tool list gets.
- [p3-02] If every tool's full manual went in up front, the window would have burst long ago.
- [p3-03] So by default it loads only the tool names and each service's instructions, and opens a tool's full manual only when it needs it.
- [p3-04] In manual mode, outside tools you haven't allowed yet still ask you first.

- [p3-05] Before plugging in any outside app, make sure you trust it.
- [p3-06] Pages or records pulled from outside can hide hostile text that quietly steers AI into doing something else.

## P4 All This Gear on One Desk, Won't It Collapse?

> Frame: Docs and deploy devices sit steadily in the port dock as your pointer steps back outside the tray. The camera slowly pulls far back, revealing power strip, breaker box, clips, checklist, bookshelf, drawers, memory box, task cards, pager, alarm clock, mailboxes, and universal port filling the whole desk in order.

- [p4-01] With this universal port, even copy-pasting from outside apps is finally off your hands.
- [p4-02] Yet take one step back, and look across this desk.

- [p4-03] Some parts act, some guard, some remember, and some wake Claude up on time, all packed in side by side.
- [p4-04] With this many abilities crammed onto one desk, shouldn't the whole thing be a mess by now?

- [p4-05] This episode draws on the open-source course Learn Claude Code.
