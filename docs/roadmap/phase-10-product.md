# Phase 10: Product (from an idea to a list of changes)

**Status:** not started · **Depends on:** 3, 4c, 5 · **Stages:** an outer workflow around the pipeline; names to be decided

Numbered 10 so the other phases keep their numbers. "Product" is a working name.

## Goal

The owner gives an idea for a whole product, such as "I want a 3D game", and SteerMe builds it from scratch. The outer
workflow turns the idea into an ordered list of small changes. Each change then goes through the normal pipeline, from the
Initial Prompt to the merge, and the product grows with each one.

## Already decided

- Building a product from scratch is a goal of SteerMe ([pipeline.md](../pipeline.md), the owner's words).
- It gets its own phase (owner, 2026-12-13). The owner expects an outer workflow of its own that reuses the current
  pipeline. The current plan goes on unchanged.
- `steer init <name>` (phase 3, question 15) creates the empty project: folder, private GitHub repo, starter settings.

## Until this phase is built

The owner can build a new product with the normal pipeline: `steer init`, then one `steer new` per change, with the list
of changes kept by hand. The first change is usually a feature.

## Starting proposal (the agent's, talked through on 2026-12-13, not decided)

| # | Step | Who | Result | Reuses |
|---|---|---|---|---|
| 1 | Idea | the owner | a short form: what, for whom, examples they like | Initial Prompt |
| 2 | Questions | AI asks, the owner answers | the big choices: platform, kind of product, tools | Devil's Advocate |
| 3 | Product description | AI writes, the owner approves | 1–2 pages every later change can read | Charter |
| 4 | List of changes | AI writes, the owner approves | an ordered list, the smallest working version first | new |

After that, the outer loop: take the next item, run it through the normal pipeline, the owner tries the result, the owner
looks at the list again (keep, reorder, add, remove), then the next item.

## The owner's idea: topics first, then phases (2026-12-13, an idea, not decided)

The first thing that happens to a product idea is that it is cut into **topics**. A topic covers one core function of the
product, or one extension if there are any. Under each topic sit **phases**, each covering one topic. Every phase then
runs through the normal pipeline: the pipeline splits it into task groups and tasks (the Decomposer stage) and codes them.

```
Product idea
  └─ Topics            core functions, and extensions if there are any
       └─ Phases       each covers one topic
            └─ run through the pipeline: task groups → tasks → code
```

The details are for a later talk. Points to settle then:

- This puts a step before the "list of changes" (step 4 above): the topics come first and the phases come out of them.
  The list of changes may turn out to be the list of phases.
- **A name clash:** "phase" already means a step of SteerMe's own roadmap. A product's phases need another word, or a
  clear "product phase", or the docs will be confusing.
- How a phase relates to a change (the unit the pipeline runs today): is a phase one change, or a group of changes?
- The whole hierarchy is discussed together in [phase 4b](phase-4b-planitarium-to-assembler.md), question 35, after a research
  and a study lesson for the owner (owner, 2026-12-14).

## Discuss first

1. **The steps and their names:** are the four steps right, and what are they called?
   *Rec:* the four above, seen by the owner as one block. The owner names them.
   Answer: _open_
2. **Approvals:** the description and the list together, or separately?
   *Rec:* separately, because the list depends on the description. It matches the separate Charter and plan approvals.
   Answer: _open_
3. **The outer loop:** does the next change start by itself after a merge, or does the owner start it?
   *Rec:* the owner starts it, after trying the last result and looking at the list.
   Answer: _open_
4. **Where the product description lives,** and how every later change gets it without the owner repeating it.
   *Rec:* in the project's repo, with a short version in the project's own instruction file (from phase 3, question 32,
   point 6).
   Answer: _open_
5. **Where the list lives:** it is close to the owner's idea of a backlog across all projects
   ([pipeline.md](../pipeline.md), section 6).
   *Rec:* decide both together, so there is one list and not two. An item fills in the Initial Prompt form of its change.
   Answer: _open_
6. **How big the first version may be, and how small each item.**
   *Rec:* the smallest version the owner can try; each item gives something to see or try. A change that the Prompt Factory sizes L
   is a sign that the item should be split.
   Answer: _open_
7. **When the idea changes halfway:** who updates the description and the list, and what happens to a running change?
   *Rec:* the owner asks for it, AI proposes the edit, the owner approves; a running change finishes or is dropped first.
   Answer: _open_
8. **What can't be tested automatically** (fun, looks, sound): how does the owner's opinion after trying it come back in?
   *Rec:* as `manual` criteria in the Charter, and as new or changed items on the list.
   Answer: _open_
9. **What isn't code** (3D models, pictures, music): where it comes from, what it costs and who checks the licence.
   *Rec:* start with free libraries; AI-made material later. Needs research.
   Answer: _open_
10. **An existing project with a big new part:** can the same workflow start from an existing repo?
    *Rec:* yes, without `steer init`; the steps stay the same.
    Answer: _open_
11. **When to build it:** right after phase 5, after the trial, or after phase 7, which builds the Devil's Advocate?
    *Rec:* decide at the checkpoint. The normal pipeline has to finish whole changes first.
    Answer: _open_
12. **A "new project" tab in the UI** (owner, 2026-12-14, an idea, not decided): one tab starts a new product from scratch,
    another manages an existing project with the normal pipeline ([phase 6](phase-6-progress-page.md), question 10). What
    does the new-project tab need: which fields, steps and approvals? It follows from questions 1–3.
    Answer: _open_
13. **The development approach of a new product** (owner, 2026-12-14): is it fixed for every product or chosen at the start?
    The general question is in [phase 4b](phase-4b-planitarium-to-assembler.md), question 34; settle that first.
    Answer: _open_

## Build steps (draft)

Written after the questions are answered.

## Done when

A small new product goes from an idea to a first version the owner can try, through `steer init`, an approved description
and list, and at least two changes merged one after the other.

## Log

- 2026-12-13: created at the owner's request while going through the Initial Prompt block. Nothing here is built or decided
  beyond "Already decided".
- 2026-12-13: the owner's idea added (topics first, then phases, then the pipeline's task groups and tasks). An idea only;
  details later.
- 2026-12-14: questions 12 (the "new project" tab) and 13 (development approach) added by the owner. Not discussed yet.
- 2026-12-14: the hierarchy gets a research and a study lesson before it is discussed (phase 4, question 35).
