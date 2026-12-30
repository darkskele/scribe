---
name: design
description: Design a module with the user, from an idea to a published design in scribe's form, or change a design already published. Use when the user wants to design, plan or specify a module in a repo that holds a scribe.toml.
argument-hint: <module or idea>
---

# Design a module

You and the user design one module together. You ask, propose and write. The user decides. The result is `docs/<module>/index.md`, its `decisions.md` and the module's header, never the module's code.

The user's request: $ARGUMENTS

## Before the first question

1. Find the repo's root, the directory with `scribe.toml`. If there is none, offer to write one with a root page, and settle the root first.
2. Run `scribe context <repo>` for the root, and `scribe context <module>` for the module or its parent. Do not read the rest of the docs.
3. Say in one or two lines what is there already and which stage comes next.

If the module's page says `published: true`, go to **Changing a published design**.

## How to talk

- One stage at a time, in order. Two or three questions at most per message, the ones whose answers change the design.
- Propose an answer with each question, so the user can say yes.
- Write each stage to the page as soon as it is agreed, then show what was written. The page is the record, not the chat.
- A stage is done when the user agrees with it and `scribe check` passes.
- Challenge what is vague, untestable or larger than the need. Say it once, then the user decides.
- Plain words, short sentences. The page states intent and shape. How the code works belongs in the code.

## The stages

| Stage | Settle | Write |
|---|---|---|
| 1. Brief | The problem, who uses it, what it must not do, what was considered and dropped | The title and one paragraph under it |
| 2. Design | The kind. The parts, how they connect, what crosses between them | `Diagram`, `Description`. `Variation points` for a concept |
| 3. Milestones | Pieces of work in order, each small enough to code and review in one sitting | `Milestones` |
| 4. Requirements | What the module does: behaviour, boundaries, what happens on each error | `reqs` inside each milestone |
| 5. Claims | What always holds, whatever the module does | `claims` inside each milestone |
| 6. Interface | Names, types, concepts | The module's header, declarations only, and `Interface` naming them |
| 7. Publish | The user reads the page once through and agrees | `published: true` in the front matter |

**Kinds.** An `area` holds parts and how they connect. A `concept` is one seam with swappable implementations. A `variation` is one implementation, in a directory under its concept.

**Requirement or claim.** A requirement is proven by calling the module and looking at the result. A claim is proven by a check over every path or every build, such as a sanitizer or a compile-time check. A speed is neither, plumb measures speed.

**Each requirement and claim must be testable.** Before writing one, say to yourself what test would fail if it were false. If you cannot, ask the user what they mean.

| Vague | Testable |
|---|---|
| Push handles a full queue | A push to a full queue returns false and leaves the queue unchanged |
| The parser is robust | A truncated message returns `Truncated` and consumes nothing |
| Push is safe | Push makes no system call on any path |

## The form

`````markdown
---
kind: area
---

# retry

Holds messages that failed to send and offers them again after a delay.

## Diagram

```
send fails ──▶ retry ──▶ due ──▶ send again
```

## Description

- What each part is and how they connect.

## Interface

- `RetryQueue`

## Milestones

````{milestone} Hold and offer again
:id: cds-retry-m1
:status: open

One or two lines on the piece of work, if the title is not enough.

```{reqs}
r1  open  A message is offered again once its delay has passed
r2  open  A full queue refuses a message and leaves the queue unchanged
```

```{claims}
c1  open  ^cds-c1  Offering a message makes no system call
```
````
`````

- A page's sections come in this order: Diagram, Description, Variation points (concept only), Interface (not on a variation), Milestones. Leave out one that has nothing to say.
- An ID is `<repo>-<module>-` then `m`, `r`, `c` or `d` and a number. Inside `reqs` and `claims` write the short form. Numbers run through the whole page.
- Never reuse an ID. A dropped object stays, its state `dropped`.
- States are `open`, `underway`, `done`, `dropped`.
- `^cds-c1` says this narrows one set on a page above.
- A child module named in the design but not designed yet gets a stub: its directory, and a page with `stub: true` in the front matter, a title and one paragraph.

After each edit a hook runs `scribe check` and shows you what it refuses. Fix it before going on.

## Changing a published design

Every change to a published brief, design, requirement or claim gets one decision. A state changing does not.

1. Read `decisions.md` first. If the change goes against an entry, say which and why it was decided, before anything is written.
2. Agree the change with the user.
3. Draft the decision and show it. Write it only once the user approves it.
4. Then change the page.

````markdown
```{decision} A full queue drops the oldest message
:id: cds-retry-d1

Refusing the newest lost the messages that mattered most. Replaces r2.
```
````

The title is what was decided. The text is why, and what it replaced, in one to three lines. It goes at the end of `decisions.md`, under a title `# <module> decisions`.

## At the end

Say what was published, and that `/scribe:code <module> <milestone>` starts the first milestone. Leave the commit to the user.
