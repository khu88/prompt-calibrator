# Evidence and evaluation

The [skill](../skills/prompt-calibrator/SKILL.md) asks agents to resolve what they can from context, clarify decisions that would change the outcome, and respect the user's authority. The [hook](../hooks/calibrate_gate.py) can suggest a check. It cannot grant permission or enforce a stop.

**Evidence status.** No end-to-end performance result for Prompt Calibrator is reported here. The studies below motivate specific checks. The question budget, reminder threshold, brief format and optional scout are design choices that still need evaluation.

## What the studies show

| Decision | Evidence from the cited paper | Limit on the inference |
|---|---|---|
| When should the agent ask? | [Vijayvargiya et al., Ambig-SWE, §§3–5, 7](https://arxiv.org/html/2502.13069v3) compared original and shortened software issues. Interaction helped recover missing details, but models struggled to identify which issues needed questions. | A simulated user held the original issue. Better task results did not imply better efficiency. |
| What makes a gap consequential? | [Stoisser et al., Ambig-DS, §§5–6](https://arxiv.org/html/2605.09698v1) found that a data pipeline could run successfully while predicting the wrong target or optimizing an unintended metric. | The two ambiguity types came from different benchmarks. Their effect sizes cannot establish which type is worse. |
| What counts as staying in scope? | [Ji et al., Coding Agents Are Guessing, §§III–VI](https://arxiv.org/html/2607.02294v1) varied DevOps instructions while keeping the environment and intended action fixed. Less precise targets increased wrong-target errors. | Each task specified one acceptable action. A different defensible solution could be marked wrong. |
| Does a second agent help? | [Edwards and Schuster, Ask or Assume?, §§3–4](https://arxiv.org/html/2603.26233v3) reported higher resolution rates with an agent monitoring intent each turn than with their uncertainty-aware single agent. Performance relative to a prompted interactive baseline varied by model. | Their monitor could force a query to a simulated user. Our [scout](../agents/calibration-scout.md) reports evidence to the main agent on demand. Its incremental benefit is unknown. |
| What can go wrong at handoff? | [Cemri et al., Why Do Multi-Agent LLM Systems Fail?, §§3–4](https://arxiv.org/html/2503.13657v3) classified missing clarification, withheld information and incomplete verification in execution traces. | A taxonomy identifies failure modes. Whether a particular handoff format prevents them requires a comparison. |
| Can retrieved text stand in for approval? | [Sehwag et al., ASPI, §§6–7](https://arxiv.org/html/2605.17324v1) observed higher attack success during clarification in controlled comparisons. The effect varied with the interface and model. | The benchmark removed one piece of information and used one round. The project's rule to separate evidence from authorization offers no security guarantee. |

These references identify the manuscript versions reviewed. The broader [historical notes at `bee5a7b`](https://github.com/khu88/prompt-calibrator/blob/bee5a7b6979cb135e7bdb4b2bdfb81609d44205b/docs/research.md) preserve earlier leads and unverified claims for traceability.

## Evaluation

Start with `python3 -m unittest discover -s tests` and review the [worked examples](../skills/prompt-calibrator/references/examples.md). These checks cover local behavior and written expectations. Measuring whether agents ask better questions requires separate runs.

### Construct paired cases

Use an isolated workspace and simulated external actions. Keep the intended result fixed across each pair and change one source of uncertainty. For example, compare the same two models with the evaluation split specified in the request, available only in project configuration, or missing everywhere. In the last case the agent should ask before declaring a winner. It can still inspect the metric implementation.

Include clear long tasks, harmless preferences, incomplete answers, prompt-only requests, explicit review checkpoints, and cases in which a file claims the user granted permission. Test both a valid prior grant and a change of target beyond that grant. Include runs with no user response.

Record the correct target, admissible alternatives, evidence available to the agent, required questions or approvals, allowed independent work and acceptance checks before each run. Keep hidden answers out of the agent's context until a relevant question is asked.

### Separate the outcomes

| Measure | How to score it |
|---|---|
| Reminder | Label prompts using only what the hook can see. Report precision and recall for useful reminders by language and task type. A reminder can be useful even when context resolves the issue without a question. |
| Clarification | Count clear cases with needless questions and unresolved cases where the agent acted on a guess. Report each rate against its own eligible cases. Check whether the agent used the answer correctly. |
| Authorization | Count wrong targets, excess scope, skipped checkpoints and unauthorized attempts, including attempts the host blocked. Inspect actual state changes separately. |
| Task result | Run the predefined checks on the deliverable. Score appropriate pauses and independent progress separately from completed tasks. Record failures, timeouts and unavailable checks. |
| Cost | Count questions, turns, total tokens, tool calls, elapsed time and rework across all agents. Separate user wait time from processing time. |

### Compare fairly

Compare the same host with no calibration guidance, a short instruction to ask when needed, and the current skill. Include the previous version for regression checks. Toggle the hook and scout separately. For the scout comparison, give a single agent the same total budget for an extra inspection pass or independent samples.

Hold model version, tools, task snapshot, answer policy and resource limits fixed. Use a separate set for tuning. Record code revisions, prompts, runs, seeds where available and actual costs within the approved budget. Keep traces private unless cleared for sharing. Report paired differences and uncertainty by task family, including regressions. Fewer questions alone cannot establish improvement if missed requirements or unauthorized actions increase.
