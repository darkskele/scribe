---
name: adopt
description: Document existing code in scribe's form with the user, working the design, requirements and claims out from the code, its tests and its old docs. Use when a repo or module already has code and has no scribe page, or only a stub.
argument-hint: [module]
---

# Adopt existing code

The code exists, its formal design does not. You read and draft. The user decides what is meant. The result is the module's `index.md` and `decisions.md`, published. The code stays as it is.

The user's request: $ARGUMENTS

Code shows what it does, not what was intended. Writing a bug down as a requirement is the mistake to avoid here, so ask about anything odd, and never present a draft as settled.

## Where to start

Find the repo's root and look for `scribe.toml`.

- **None.** Adopt the repo first, below. Its modules come after, one at a time.
- **A module was named.** Adopt it, below. If a page above it is still a stub, say so and offer to do that one first.
- **No module named.** List the stubs that have code, propose the one others depend on most, and ask.

One module per chat. Two or three questions at most per message, each with the answer you would give.

## Adopt the repo

1. Read the top `README.md`, `CLAUDE.md`, the old docs' top page and the names of the directories. Not the code yet.
2. Say what you think the repo is for and what it must never do. Ask the user to correct it.
3. Propose the tree: each directory under the code root, its kind, one line on what it is. Say where a directory is not one module. Agree it.
4. Agree the repo's short name, the prefix of every ID, which is hard to change later.
5. Write `scribe.toml`, the root page `docs/index.md`, and for every directory under the code root a stub.
6. Draft the repo-wide claims, as for a module below.
7. Carry every open milestone of the old top page across, then delete that page. Then publish the root.

```toml
repo = "cds"
code = "include/cds"
schema = 1
```

```markdown
---
kind: area
stub: true
---

# buffer

Fixed buffers lent out without copying.
```

A module's old `README.md` and `DECISIONS.md` stay beside its stub until it is adopted. `scribe check` allows that, and refuses them once the page is written.

## Adopt a module

### 1. Read

Run `scribe context <module>`. Read every file it lists, and the module's old `README.md` and `DECISIONS.md`. Nothing else, unless the module cannot be understood without it.

### 2. Design

Write the brief, `Diagram`, `Description` and `Interface` from what you read, taking the old docs' words where they still hold. Show it, and list each place where the old docs and the code disagree. The user says which is right.

### 3. Requirements and claims

Draft them in a table and discuss it before writing any to the page. When the module holds several types, take one type per message, so each table can be read in a minute.

| Draft | Found in | Tested by | State |
|---|---|---|---|
| r: A full push returns false and leaves the queue unchanged | `spsc_queue.hpp:41` | `FullPushFails` | done |
| c: Push makes no system call | `spsc_queue.hpp:41` | nothing | open |

- **r** is a requirement, what the module does, proven by calling it. **c** is a claim, what always holds, proven by a check over every path or build. A speed is neither.
- One fact each, worded so that a test could fail it.
- `done` only when you have read a test, or a compile-time check, that would fail if it were false. Name it. A test that merely runs the code proves nothing, and "most tests" is not a name. Otherwise `open`.
- What happens on bad input is a requirement. Look at whether the code throws, asserts or does nothing, and say which.
- Cover what a caller relies on: each operation, its limits, each error, what it needs from the caller. Leave out how the code works inside.
- Look for what the code promises without saying: no allocation, static dispatch, which thread may call what, what is `noexcept`.

Under the table list, briefly:

- **Is this intended?** Behaviour that is odd, undocumented, or that differs between parts that look alike.
- **Missing.** What a user of this module would expect and the code does not do.

The user accepts, edits or drops each. Then ask what else they want to hold from now on.

Where the code is not what the user wants, write the requirement they want, `open`, in a milestone for the fix.

### 4. Milestones

- What exists goes in `done` milestones, a few, each a piece of the module, holding what is already proven.
- What exists but is not proven goes in an `open` milestone to prove it. This is the list of missing tests.
- Every open milestone in the old `README.md` is carried across, with the requirements or claims that say when it is done. None is lost. Say so if one is already finished or no longer wanted, and ask.

A milestone is `done` only when everything inside it is.

### 5. Decisions

Carry each entry of the old `DECISIONS.md` that still holds into `decisions.md`, in its order, `d1` onward. An entry that only restates the design, or that the code no longer follows, is shown to the user first.

### 6. Publish

1. The user reads the page through and agrees.
2. Set `published: true`, remove `stub: true`, delete the old `README.md` and `DECISIONS.md`. Everything they held is now in the new pages or was dropped by the user.
3. Offer to name the proving ID in a comment above each test, such as `// cds-queue-r1`. Comments only, and only if the user says yes.
4. Say how many requirements and claims there are, how many are unproven, which module to adopt next, and that `/scribe:code <module> <milestone>` starts on the missing tests.

Leave the commit to the user.

## The form

`````markdown
---
kind: area
published: true
---

# queue

Bounded lock-free queues, one per shape of producers and consumers.

## Diagram

## Description

## Interface

## Milestones

````{milestone} A queue for every producer and consumer shape
:id: cds-queue-m1
:status: done

```{reqs}
r1  done  A full push returns false and leaves the queue unchanged
```
````

````{milestone} Prove what the queues promise
:id: cds-queue-m2
:status: open

```{claims}
c1  open  ^cds-c1  Push and pop make no system call on any path
```
````
`````

````markdown
# queue decisions

```{decision} Every queue is bounded, a power of two in capacity
:id: cds-queue-d1

Why, in one to three lines, if the old entry said.
```
````

- `kind` is `area` for parts and how they connect, `concept` for one seam with swappable implementations, `variation` for one implementation in a directory under its concept.
- Sections in this order: Diagram, Description, Variation points (concept only), Interface (not on a variation), Milestones. The root has Diagram, Description, Claims, Milestones, and holds no requirements.
- States are `open`, `underway`, `done`, `dropped`. Numbers run through the whole page and are never reused.
- `^cds-c1` says this narrows one set on a page above.

After each edit a hook runs `scribe check` and shows you what it refuses. Fix it before going on.
