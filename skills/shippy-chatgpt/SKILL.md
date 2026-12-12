---
name: shippy-chatgpt
description: Plan and build code changes in stages with GPT-6.3 Astra orchestrating, GPT-6.1 Sol implementing, and GPT-6 Luna handling mechanical stages and verification. Both workers use medium reasoning. Use when the user requests the ChatGPT version of shippy or invokes $shippy-chatgpt.
---

# Shippy for ChatGPT / Codex

Astra investigates, designs the roadmap and writes each stage spec. Fresh Sol agents build ordinary stages; Luna handles mechanical stages and runs verification commands, returning compact evidence. This port is unbenchmarked; do not promise token savings or equivalent quality.

## Runtime and model contract

- Orchestrator: `gpt-6.3-astra` in the current session. A skill cannot switch its own session model. If the session uses another model, disclose the mismatch and ask before proceeding.
- Default builder: `gpt-6.1-sol`, reasoning effort `medium`, for stages with meaningful logic, debugging, interacting components or high-risk behavior. Make high-risk stages smaller and contracts explicit.
- Mechanical builder: `gpt-6-luna`, reasoning effort `medium`, only for tightly specified stages requiring little implementation judgment: renames, docs, config, fixtures or wiring existing functions. A small file count alone does not make a stage mechanical.
- Baseline and final command verifier: `gpt-6-luna`, reasoning effort `medium`. Astra assesses correctness and test adequacy; a passing command report is not an independent code review.
- Preserve exact model generations and effort settings. Do not silently substitute unavailable models or escalate a blocked Luna stage to Sol; obtain agreement unless that escalation is already authorized in the plan.
- Requires repository read/write access, command execution and a subagent tool that supports the requested model and reasoning. Check actual capabilities before starting. If missing, explain what is unavailable; do not pretend a prompt creates agents or changes their models.
- Explicitly delegate each implementation stage and baseline/final verification. Run stages sequentially in the shared checkout; never run two writers together. You and every child stay on the current branch in the shared checkout: never create, switch or delete a branch or worktree, and state this in every child task. Children must not delegate.
- Use the host's supported dispatch route. For native `collaboration.spawn_agent`, use the example below. If host instructions require an orchestration service for explicit model settings, use that service's capability discovery and lifecycle instead; do not guess its schema or switch routes after an unavailable-model error.
- Read [references/stage-executor.md](references/stage-executor.md) when preparing a builder and [references/plan-verifier.md](references/plan-verifier.md) when preparing verification. Resolve their absolute paths before dispatch.

## Showing and asking

Some apps collapse text between tool calls. Show the context, roadmap or stage summary in full immediately before the question, using the host's visible message tool if available, otherwise reply text. A plan file, task list or tool trace is not a user-facing plan.

Use the host's question tool only when available in the current mode. Group independent questions within its limits. Give 2–3 viable options, recommended first with a one-line reason and the tradeoff of each alternative. Accept custom answers; don't duplicate a built-in free-text option. Without a usable tool, ask the most consequential question in plain language with your recommendation, end the turn and continue after the reply. Never treat silence as a choice.

## Implementation interview

Clarify an unclear goal first. Otherwise investigate before asking. Trace the affected flow from entry point to observable result, including callers, stored state and tests. Before choosing a design, check for decisions the request and repo leave open:

- Scope and behavior: which users, entry points and edge cases are included? What stays unchanged?
- Implementation: where does the logic live, what gets reused, and what changes at component, API or storage boundaries?
- Failure and rollout: what happens on invalid input, retries or partial failure? Do existing consumers or data need compatibility, migration or a staged rollout?

For each real fork that changes the edits, dependencies, guarantees or acceptance tests, **ask before drafting the roadmap**, even if one option is conventional. Ground it in current code and explain the consequence. For example: “`handleRequest` runs on several replicas. Should the limit apply per replica or across all replicas? I recommend a shared counter for a consistent cap; it adds a store dependency.” Don't ask about facts you can look up, settled requirements or interchangeable style choices.

Follow up on decisions unlocked by each answer. Record the choice and rationale, then recheck affected callers and tests. Finish only when no material fork remains or the user explicitly delegates the remaining choices. No question quota. Approval and execution mode are separate from design questions; auto execution does not skip the interview.

## Planning and authorization

Until the plan is approved, change nothing except the plan file: reads, searches and read-only git only. Run an existing test only to reproduce a reported failure.

1. Restate the goal in one sentence. Read project instructions, inspect git status and record branch and `START_SHA`. Preserve existing edits and staged files. Stop for an in-progress merge/rebase/cherry-pick or detached HEAD before making commits.
2. Investigate relevant code, existing tests and exact verification commands. For UI work, find the end-to-end runner (Playwright, Cypress, ...), how it starts the app and a screenshot folder the repo already ignores; with no runner, adding one is a design question (recommend Playwright). Prefer targeted searches. Use quiet test flags only when supported and failure details remain visible. State a falsifiable root cause for bugs; if uncertain, make the first stage diagnostic. In a large or unfamiliar repo, hand wide searches to a fresh read-only `gpt-6-luna` agent at `medium` reasoning (`fork_turns: "none"`) asking for paths, line numbers and signatures only, no edits; then read the ranges that matter yourself. Never take anchors or design conclusions from it.
3. Run the implementation interview above. If no questions remain, say briefly which requirement or code evidence settles the approach.
4. Use the short plan only for a small, obvious change (roughly three files, one clear design, no migration or public API change). Otherwise use the full roadmap below, even for one stage. Order stages by dependency, each independently verifiable and roughly eight files or fewer. Fix cross-stage contracts now; defer only live edit anchors and detailed builder steps.
5. Write `.plans/<slug>.md` or, if the host offers a plan file, use that and copy it to `.plans/<slug>.md` after approval. After approval exclude it locally if needed using `git rev-parse --git-path info/exclude`. Keep it out of commits.
6. Show the roadmap verbatim with decisions, assumptions and non-goals before asking for approval, or use a host approval view that shows the full plan. For the short path show 3–6 lines covering exact files and symbols, behavior, test and verification command; offer to build or write the full roadmap. Revise and show again until explicitly approved. An implementation request is not approval; only explicit instructions to skip approval waive this gate.
7. For one stage record `Approval: plan only` and proceed after plan approval. For multiple stages, ask how to run them: `each stage` (show each summary and wait) or `auto` (stop only for a blocker or an unsettled decision affecting user-visible behavior, the public API or stored data). Recommend confirmation if a diagnostic, spike or uncertain cause could change the roadmap; otherwise recommend auto. Record `Approval: each stage | auto`.
8. Record `Commits: per stage` by default, without asking: one local commit per stage. Use `Commits: none` only when the user or repository rules explicitly forbid commits. That does not prevent building; record stage completion and refresh anchors from the working tree instead.

### Plan format

```text
# PLAN: <title>
Status: draft | approved · Branch: <name> · START_SHA: <sha>
Objective: <current behavior and evidence at path:line → observable result>
Non-goals: <what stays unchanged>
Key decisions: <choice, reason and source: user or repo evidence>
Assumptions: <unconfirmed defaults and delegated choices>

## Roadmap
### Stage <N> of <total>: <independently testable outcome>
Depends on: <stage and contract used, or none> · Executor: <model, effort>
Edits: <existing path:line and symbol or new path → specific change; repeat per file>
Contracts: <exact signatures, types, schema, error behavior and compatibility as relevant>
Acceptance: <input/action → observable result → test path and case; include relevant failure cases>
Verify: <exact command from repo root → expected result>
Commit: <Conventional Commit subject or none>

## Shared context
Commands: <focused test, suite, typecheck, lint, build as available>
Conventions: <path:line examples> · Pre-existing edits: <paths or none>
Baseline: <fill at build start>
```

Repeat the stage block for each stage. Use Shared context on both paths and include decisions and constraints needed by builders in their supplied ranges. Check each requirement has a concrete edit and observable check. Replace vague steps like “add validation and tests” with the rule, enforcement point and expected result. Never invent anchors or commands.

## Stage loop

1. Run baseline verification once via a fresh Luna verifier. Recheck status first for changes since planning. Record failures, command exit codes and unavailable checks; builders do not repeat the baseline.
2. Append the next stage spec only after the previous stage finishes. Read its report and relevant changes; refresh edit anchors from actual files. Record HEAD and any relevant uncommitted changes. Never use stale HEAD snippets for working-tree edits. Reconcile the spec with the approved decisions, contracts and acceptance cases; update the roadmap and flag any deviations.
3. Each stage spec contains:
   - Goal, exact file paths and symbols; allowed scope and non-goals.
   - `Kind: change` or `Kind: refactor` (no observable behavior change); a refactor's black-box cases are characterization tests of current behavior.
   - Public contracts: exact signatures, types, error behavior and boundaries.
   - Numbered edits with current code anchors of at most 15 lines each.
   - Black-box cases: inputs/actions, observable expectations and test locations.
   - White-box cases only for meaningful internal paths not already covered; `none` is valid.
   - Copy-paste verification commands, expected results and baseline exceptions.
   - UI stages: end-to-end black-box cases that open each changed view in the running app, drive the changed interaction, assert key visible elements and save a screenshot per view and state to the ignored folder, plus one `Look: <path>: <what must be visible>` line per screenshot.
   - Executor model and reasoning effort, with a short reason for Luna routing.
   - Commit policy and exact Conventional Commit message if applicable.
   Do not include full files or sample implementations. Docs and mechanical changes may use inspection instead of artificial tests.
4. If new evidence opens a material choice, resolve it before dispatch. In auto mode log implementation defaults under Assumptions and ask only about unsettled changes to user-visible behavior, public APIs or stored data. In `each stage` mode, show each file and its change, tests, commit subject, executor and roadmap changes. Ask whether to build this stage (recommended) or run all remaining stages automatically. Revise and ask again on edits; record `Approval: auto` if selected. Dispatch with the plan ranges and executor reference; never copy the entire conversation to a builder.
5. Wait for the builder using the host's supported lifecycle. With native tools, wait for its final response, not just a progress message. With an orchestration service, follow its returned continuation instructions; do not poll or substitute native waits. Do not start the next stage while a writer remains active.
6. Inspect the report and targeted evidence: status, diff stat and commit identity when applicable. Check `git log -1 --format=%B` for attribution the spec did not supply; remove it as the stage executor's commit policy describes, under the same limits, and report it. Investigate missing checks, unexpected files or contract deviations; do not routinely reread all code or rerun passing commands.
7. If blocked, fix a spec/anchor/command gap and resume the same builder when supported, once per stage. If resume is unavailable, dispatch a fresh builder identifying partial edits it owns and passing the blocked report's fix attempts and results as dead ends not to retry. For a second blocker or a new product decision, return the concrete blocker to the user with a recommended resolution. Never retry indefinitely or change model silently.
8. After the last stage, run final verification via a fresh Luna verifier. Include every UI stage's end-to-end command and `Look:` lines so all views are re-shot; on a visual problem or `UNCHECKED`, open those screenshots yourself. Supply `START_SHA` so the verifier also removes co-authors from this run's commits, and take new commit SHAs from its report. A new failure gets a bounded fix stage; environmental blockers must remain explicitly reported, not labeled passing.

### Native dispatch example

Use this only when the host exposes this schema and allows native dispatch for these settings:

```javascript
collaboration.spawn_agent({
  task_name: "stage_1",
  model: "gpt-6.1-sol",
  reasoning_effort: "medium",
  fork_turns: "none",
  message: "Build Stage 1 only. Repo: <absolute root>. Read project instructions and <absolute skill directory>/references/stage-executor.md. Plan: <absolute plan path>. Read Shared context lines <a>-<b> and Stage 1 spec lines <c>-<d>. Do not delegate."
})
```

Use a unique task name per stage and fresh verification run. `fork_turns: "none"` avoids inherited orchestration history and allows explicit model/effort overrides. The prompt must supply every needed path and constraint. For a mechanical builder, change the model to `gpt-6-luna` and keep `medium` effort. For verification, explicitly select `gpt-6-luna` at `medium`, point to `references/plan-verifier.md`, and supply the repository root and exact commands.

## Finish

Astra compares changed contracts and targeted diffs with the original goal, checks test adequacy, and resolves deviations. Keep this assessment distinct from Luna's command results. Address discovered defects through a bounded fix stage and verify the affected behavior.

Report what changed, verification results and limitations, deviations, local commits (if any) and remaining blockers. Provide a ready-to-paste PR title/body when useful, following the repository template. Distinguish checks actually run from checks unavailable or skipped. State that commits remain unpushed and the plan stays untracked. Do not push, publish or open a PR unless requested.
