# Capability Router — synthetic governance reference

Which AI lane is eligible for a specific task, and among eligible lanes, which has the strongest evidence?

This standalone offline reference illustrates permission-first AI routing. It produces a recommendation with a readable decision trace, never an API call, tool invocation, approval or actual action. All operators, grants, lanes, trial results and costs are fictional.

## Run in under two minutes

Python 3.10 or later; no dependencies, credentials or network calls:

```sh
python -m demo
python -m unittest discover -s tests -v
```

In the first scenario, a low-cost lane with perfect fictional observations cannot receive restricted data because its inference location is not allowed. The more expensive eligible lane is recommended. Other scenarios demonstrate revocation, missing evidence, no eligible lane, and a cost tie-break when equally capable lanes qualify.

## Design

1. Verify the actor, active task-specific grant, consent, known data classification and requested tool authority.
2. Filter lanes using explicitly granted lane IDs, inference location (not tool location), supported data classification, tool capabilities, availability and budget.
3. Reject missing or invalid evidence, evidence for a different task and evidence with fewer than three observations.
4. Rank only remaining lanes by observed pass fraction, lowest cost and stable ID.
5. Return a recommendation and structured reasons, or human review if nothing qualifies. A changed grant is provided on the next call; cached selection is not authority.

The sample's simple threshold is educational, not a statistically justified assurance standard. In production evidence needs independent validation, representative tests, calibrated uncertainty, current policy, source/version/time provenance and monitoring. Passing a benchmark never confers authority. Unknown costs and unknown locations fail closed.

## Boundaries

Inputs are typed, trusted snapshots constructed by the caller, not untrusted model output. This library does not authenticate identities, enforce actual access, verify consent, validate data classifications, measure model quality, check service availability or reserve spending. A real system must authenticate and validate these inputs, enforce per-tool permissions and budget at execution time, and reject stale grants. The example never receives task contents, authentic credentials or records and writes no data.

The observed pass fractions are illustrative, not real model performance or claims about commercial providers. Human review is a stop state, not automatic authorization. No provider integrations or external tools are included.
