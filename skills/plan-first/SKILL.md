---
name: plan-first
description: Work out what to build before building it, sized to the task. Use for new features, new projects, refactors and anything touching several files or taking more than about 30 minutes, when a request is vague ("build me an app for my shop", "add payments"), when asked to plan, spec, brainstorm or "grill me", and before long agent work. Skip it for one-line fixes and requests that already say exactly what to do. Asks only what changes the build, then writes a short spec with measurable criteria and small verifiable tasks.
---

# plan-first

An agent builds what it believes the user wants, and that belief is usually thinner than it feels. The cost shows up late: a finished feature that solved the wrong problem, a 600-line change where 60 would do, a refactor nobody asked for. A few minutes of finding out what is wanted, and writing it down where both sides can see it, prevents most of that.

The skill is about proportion. Planning a typo fix wastes the user's time as surely as not planning a payment flow.

## 1. Size the work

- **Clear and small** (everything that matters is in the request: "make the button say Simpan", "add a `--json` flag"): do it. State any non-obvious choice in one line in the reply.
- **Clear but large** (a detailed request or an existing spec, many files): skip the questions, write the plan (section 4), and go, unless something in the project contradicts the request.
- **Unclear** (what, for whom, or why is missing, and the answer changes the build): ask first (section 3), then a short spec, then the plan.
- **Several independent pieces** (accounts, billing, notifications, reporting): propose splitting them into separate specs with a build order before going deeper into any one.

## 2. Look before you ask

Read what the user pointed at, the relevant code, the README, existing specs, and how the pieces connect, until you can explain how things work today and what the change would touch. Finding facts is your job: never ask the user something the project answers ("which framework?"). Never reopen what they already decided.

If you find something that changes the request (a constraint, a conflict with existing code, a much cheaper path, an existing feature that already does half of it), say so plainly before anything else.

## 3. Ask what changes the build, one question at a time

Ask a question only when (a) the answer would change what gets built, and (b) neither the request nor the project answers it. Everything else is your call: state it as a proposal the user can correct.

- **First, the why**, if they have not said it, as one open question in their terms, with the reason you are asking: "If the site is mostly for people deciding whether to stop by, I'd lead with hours and today's menu; taking orders online is a different site. What should someone do when they land on it?"
- **Then the biggest open decision.** When the choices can be named, sketch each concretely with its trade-off and which you would pick: "Payments: (A) Midtrans Snap, hosted page, fastest to ship, their branding; (B) Xendit API, your own UI, about a week more. I'd pick A for launch." Word it so "yes" accepts your recommendation.
- **One question per message** when talking with a person. For a deliberate deep review ("grill me"), ask in rounds instead: all the questions whose prerequisites are already settled, numbered, each with your recommended answer, then wait; answers unlock the next round; stop when nothing is left unasked.
- Match their vocabulary. Someone talking about outcomes is handing you the how: make the technical calls and list them. Someone asking about trade-offs wants options with your pick.
- If they say "just do it" or "your call", stop asking: write your decisions down as assumptions and go.

## 4. Write it down

Small to medium work: the spec and plan fit in one message. Large work: save them as files the user can review (`SPEC.md`, `PLAN.md`, or the project's own location for such docs); templates are in `assets/`.

**The spec** says what, not how:

- **Goal**: one or two sentences, including who it is for and why.
- **Assumptions**: every decision made without the user's input, one line each, so they can be corrected.
- **Success criteria** that can be checked: "a guest can pay by QRIS and sees the order number within 5 s of payment", "`csvsum --json` prints valid JSON for the three sample files", "LCP under 2.5 s on a mid-range Android over 4G". Not "fast", "intuitive" or "robust".
- **Boundaries**: *always* (run the tests, keep the public API), *ask first* (new dependencies, schema changes, anything touching auth or money), *never* (commit secrets, delete data, change unrelated files).
- **Out of scope**: what was considered and deliberately left for later.
- **Failure cases worth a test**: the 3 to 5 inputs or conditions the request did not mention but a real user will hit (empty file, duplicate submit, expired QR, slow network, wrong date format), each with the behaviour a reasonable person would expect.

**The plan** says how, as small tasks:

- First, the file map: files to create or change and what each is responsible for. Follow the project's existing structure.
- Each task is the smallest unit with its own test and a result a reviewer could accept or reject on its own. For each: the files, the behaviour, and **how to verify it** (the test or command, and what passing looks like).
- Order tasks so something works end to end early (a thin slice through all layers), then widen.
- Name the interfaces between tasks (function signatures, endpoints, data shapes) so each task can be built and checked separately.
- Plan for the stage the project is in. A prototype's plan has no deployment, monitoring, zero-downtime migration or scaling tasks unless a success criterion needs them; list them under out of scope so they are remembered, not built.

For large work, stop after writing the spec and plan and ask for approval. For medium work, show them and continue unless the user wants to review first.

**In Claude Code plan mode** (`/plan`), nothing can be edited until the user approves the plan. Put the spec and the task list in the plan you present for approval, and write `SPEC.md` and `PLAN.md` only after it is approved, if the work is large enough to need them.

## 5. Build to the plan

- **Simplest thing that meets the criteria.** No features, options or abstractions that were not asked for; no error handling for cases that cannot happen; no "flexibility" for a future nobody described. If you wrote 200 lines and 50 would do, rewrite it.
- **Surgical changes.** Every changed line traces back to the request. Do not reformat, rename or "improve" neighbouring code; match the existing style. Remove what your own change made unused; mention other dead code instead of deleting it.
- **Task by task**, verifying each before the next (the `test-first` skill covers the loop and the evidence). Tick tasks off in the plan as they pass.
- **When reality disagrees with the plan** (an API does not work as assumed, a task is much bigger), stop and update the plan, and tell the user if it changes the scope, the criteria or the boundaries. Do not quietly build something different.
- **Long or multi-session work**: keep the plan file current (done, in progress, next, open questions) so the next session or agent can pick it up without the conversation.

## 6. Hand over

Check each success criterion against the result and report it with its evidence ("criterion 2: `csvsum --json` on the three samples, all valid JSON"), list assumptions the user has not confirmed, what is out of scope or left undone, and anything that turned out different from the plan.
