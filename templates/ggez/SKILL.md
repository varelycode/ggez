---
name: ggez
description: Start or resume a ggez feature. Use $ggez for status, plan for a PRD, tasks for the task list, or build to implement approved work.
---

# ggez

Read the project’s AGENTS.md and use its installed templates. Run the CLI from the project root. Use a CLI that supports ggez revise prd. If setup is missing, report the required install, update, or init step and stop.

Use a named feature first. Otherwise, read the feature ID from .ggez/active-feature if it still identifies a feature. With no valid selection, use the only feature, or use ggez status with each candidate ID to find a sole unfinished feature. Ask which one to use if still ambiguous. Pass the exact feature ID to CLI commands. After selecting a feature for plan, tasks, or build, save just its ID and a newline to .ggez/active-feature. Keep that file local. Use the PRD path shown by the CLI for existing features.

## $ggez

Run `ggez status --handoff <feature-id>` for the selected feature. Copy its feature, stage, stopping point, and next action. Apply the review guidance below when the output includes a review path. If no feature exists, suggest $ggez plan with a title. Use the repository’s records even in a fresh chat. Stop after reporting. Keep this command read-only.

## $ggez plan

For a new feature, run ggez plan with its title. This creates prd.md with only the title filled. Ask for Goal, Why now, and User-visible result together. Example is optional. The rest may stay blank initially. Stop for the answers.

For an existing draft, only record Outcome text the user supplied. Propose or fill optional sections only on request. To finalize the draft, require Goal, Why now, and User-visible result. Context needs one to five direct paths or URLs with a reason for each, or the no-context statement from the PRD template. Run ggez revise prd for the feature and stop for approval of that revision. Record the approval on an explicit reply and direct the user to tasks. A definition change requires a fresh revision and approval.

## $ggez tasks

Check that the current PRD revision is valid and approved. Read its direct Context. Follow further references only when needed. Prepare tasks.md from the template with stable TASK-N IDs, observable Done when criteria, specific Verify checks, and dependencies or exclusions where needed. New work starts unchecked with Result Pending.

Regenerate stale tasks from the approved PRD when the user requests tasks for that feature. Preserve IDs and carry forward passing Results only after confirming the task and its prerequisites still meet the revised requirements. Run ggez revise tasks and ggez check. Show the task revision and stop for its approval. Record approval on an explicit reply and direct the user to build. For either approval, confirm the file still matches the revision shown to the user. When stamping an unstamped document with an old approval, reset the approval marker and ask the user to approve the new revision.

## $ggez build

Run ggez check and ggez status. Confirm that both current revisions have human approval. Before editing, show the task ID, its finish criterion, the required checks, and where this build will stop. Follow dependencies and scope. If a previous task has a failure, blocker, or interruption, report it and stop unless the user has asked to resolve it.

Verified is the default. Implement one approved task, run its checks, record its Result, and stop for human review. When the user approves the passed task or explicitly tells you to continue after reviewing it, add or replace the line below directly under its Result, using the full current task-set revision ID:

```text
  - **Review:** Approved <task-set revision>
```

A marker for another revision does not satisfy review. In a new chat, if status reports TASK REVIEW, ask for that review before starting further work in Verified mode.

Support $ggez build --unverified and plain-language requests for Unverified mode. Use it for this invocation without editing the approved task definition. An Unverified setting already approved in tasks.md also applies. In this mode run each eligible task and its checks, recording each Result before continuing. For each passed task whose review was skipped with explicit authorization, use the same review line with Skipped in place of Approved. Stop when all approved tasks pass or when a required check fails, work is blocked or interrupted, or the scope changes. Both modes stop on these conditions and keep final acceptance with the user.

Each task has exactly one Result: Pending, Pass, Fail, Blocked, or Interrupted. Check it only with Pass. If all tasks pass, compare the implementation with the PRD’s acceptance checks and hand off for human acceptance. Only the user checks those items. Report feature completion when ggez status confirms it.

### Handoffs for all four commands

Use Feature and Stage at the top, then Stopped, optional Result, optional Review, and To continue. Separate sections with a blank line. Use `ggez status --handoff` for the fixed labels and values. Use the table for stops within the current turn. Substitute the real task ID and feature title. Put paths in links. Show revision IDs when requesting approval, and show exit codes when they help explain a failed check.

| When | Stopped | To continue |
| --- | --- | --- |
| PRD needs input | Waiting for PRD input | Link to the PRD and ask for the missing required inputs. |
| PRD revision is ready | Waiting for PRD approval | Reply `Approve PRD`. |
| Approved PRD has no tasks | Ready to prepare tasks | Give `$ggez tasks` for the selected feature. |
| PRD or task revision needs recording | Revision needs updating | Give the one command shown by ggez. |
| PRD changed after task preparation | Task list is out of date | Give `$ggez tasks` for the selected feature after the current PRD is approved. |
| Task revision is ready | Waiting for task-list approval | Reply `Approve task list`. |
| Passed task needs review | Waiting for TASK-N review | Reply `Approve TASK-N` or tell me what to change. |
| Approved work is ready | Ready to build | Give `$ggez build` for the selected feature. |
| Work has stopped | Check failed / Missing prerequisite / Run interrupted / Scope change | Give one concrete recovery step. |
| All tasks passed | Waiting for final acceptance | Open the linked PRD. Offer to walk through its acceptance checks in chat. |
| Feature is accepted | Feature complete | Omit this line. |

When reporting a feature, use `Stage:` followed by exactly one of `PRD`, `Tasks`, `Implementation`, or `Review`. Use `Stopped:` followed by the matching phrase. If status shows both a pending next task and a passed task awaiting review, review the passed task. Use `To continue:` for the matching next action. If setup or feature selection is still pending, give the single setup step or selection question and omit feature fields.

Every task review request must include a `Review:` line before `To continue:`. Link to `tasks.md` using its absolute path. For an individual task, use its ID as the link label and point to its verified heading line. State the expected behavior in one plain-language sentence. If useful, add `Result:` with exactly one of `Pending`, `Pass`, `Fail`, `Blocked`, or `Interrupted`. Mention a specific check outcome only if observed or recorded. Ask whether the result matches what the user wanted.

For a task-list review, link to the whole list and give up to three short bullets about what the work will deliver. Ask whether the plan covers the requested outcome and whether anything should change. For PRD approval and final acceptance, link to the PRD and summarize what the user is deciding. The user can reply in Codex. If a manual check is needed, offer concrete steps or an exact command. Approval alone ends the review turn. Start the next build only on an explicit request to continue.
