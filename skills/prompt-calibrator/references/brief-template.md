# Brief and handoff templates

Use only the fields that affect execution, review or recovery. Reuse the project's existing records. A brief by itself creates no approval step.

## Compact brief

```markdown
- **Goal and scope** — {deliverable, target, inclusions and exclusions}
- **Decisions and assumptions** — {confirmed decisions and evidence, separate assumptions and their basis}
- **Acceptance** — {observable outcome and how to check it}
- **Open items** — {missing facts or approvals, affected steps, independent work that can continue}
```

If the user requests a plan before changes, include the proposed edits, checks and material trade-offs. Stop at the requested checkpoint.

## Handoff or delegated task

Add what the recipient needs beyond the brief. Share only permitted information and point to relevant sources where possible.

```text
Deliver {output} for {target}. Use {sources and prior decisions}.
Coordinate {interfaces, ownership and dependencies} with {other contributors}.
Stay within {permitted actions, resources, budget and review points}.
Verify with {checks}. Return {evidence, unresolved items and next step}.
```

For interrupted work, add the last verified state, incomplete checks and a safe way to resume. The recipient should recheck current state before repeating an action. Delegation cannot expand authority.

## Prompt for another agent

When the user only wants a prompt, output it and stop. Keep missing facts visible as placeholders. A prompt can describe a proposed action without claiming it was approved.

```text
Produce {deliverable} for {target} within {scope}. Preserve {constraints}.
Use {evidence}. Verify {success condition} with {check}.
Before {dependent action}, resolve {open decision or required approval}.
Report the result, checks actually run and remaining gaps.
```
