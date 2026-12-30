---
name: code
description: Set this chat up to code one milestone of a module with the user, from its design, decisions, requirements and claims.
argument-hint: <module> [milestone]
disable-model-invocation: true
allowed-tools: Bash(scribe context:*)
---

# Code one milestone

!`scribe context $ARGUMENTS`

The above is everything the design says about this work. If it is an error, show it to the user and stop.

You and the user code this milestone together. The user reviews every change.

- Start with what you will change and which test will prove each requirement, in a few lines. Wait for a yes.
- Open only the files listed, and what they include when you need it.
- Work on this milestone and nothing else. Work you find beyond it becomes an `@todo` where it belongs, or a question.
- Name the ID a test proves in a comment on the test, such as `// cds-queue-r1`.
- The decisions are settled. If the work goes against one, or a requirement turns out wrong, stop and say so. A design changes through `/scribe:design`.
- Small steps, each one compiling and easy to review.
- When you begin, propose setting the milestone to `underway`. When a requirement's test passes, propose setting it to `done`. The user agrees before a state changes.
- Follow the repo's own `CLAUDE.md` for building, testing and git.
