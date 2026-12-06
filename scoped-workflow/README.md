# Scoped review, verification and repair

A runnable, original demonstration of a bounded coding-workflow pattern. All input is invented. The example runs offline using Python's standard library; no model, provider, credentials or private system is connected.

## Run

From the repository root, using Python 3.12:

```sh
python scoped-workflow/workflow.py
python -m unittest discover -s scoped-workflow -p 'test_*.py' -v
```

No installation is required. The first command prints four receipts:

| Attempt | Result | What actually runs |
| --- | --- | --- |
| Change a file outside the allowed scope | outside-scope | No formatter or checks |
| Submit an in-scope proposal without approval | awaiting-approval | No formatter or checks |
| Approve the strip-only formatter | needs-repair | Two checks run and fail capitalization |
| Approve the repaired title-case formatter | verified | Both checks run and pass |

The acceptance examples turn `  city garden  ` into `City Garden` and `  train station  ` into `Train Station`. The failed attempt remains in the receipt history after repair. Only a successful attempt receives a SHA-256 digest of its check results.

## Inspect and reuse the pattern

`Workflow.attempt(event_id, expected_revision, proposal, approved=...)` accepts only a bounded identifier, exact proposal fields, an integer revision and a boolean approval fixture. The only allowed path is `formatter.py`; it is a scope label, never a file the program opens. Formatter modes select two built-in functions, never executable user code.

An identical event replay returns the earlier receipt without another execution. Reusing an event identifier with changed proposal or approval is rejected. A new event with a stale revision is rejected. Returned receipts are independent copies, so changing a readback does not overwrite retained evidence.

The 12 behavioral tests cover approval and scope rejection, failed checks, repair history, idempotent and conflicting replays, stale revisions, unknown formatter input, strict input types, independent readbacks and the complete example.

## Evidence scope

The checks execute real local Python functions. Proposal selection and approval are scripted fixtures, not live inference, a human signature or a connection to an agent platform. The receipt digest identifies check-result bytes; it does not authenticate the operator or prove that a third party performed a check.

State is in memory and resets when the process exits. This example does not implement durable storage, concurrent writers, external actions, production access controls or a security sandbox. A real integration needs those boundaries independently verified. No course exercise source, transcript, personal record or private architecture is included. Existing repository licensing and release boundaries apply; no additional license is granted.
