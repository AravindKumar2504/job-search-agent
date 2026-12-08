# JS5's controlled failure

## My prediction (locked)

Written by me and recorded on Tuesday 2026-12-08 at 4:50 PM ET, before the failure was triggered and before I read any gate or checker code. It is
kept here word for word and is never edited; what actually happened is recorded below it, apart.

```text
B. The controlled failure

1. The failure: After I approve postings and the gate writes Jane's apply queue, someone manually edits the queue and adds a posting I never approved.

2. What should catch it: The gate itself will not catch this because it has already finished. The independent checker should detect the unauthorized posting.

3. What I expect to see: The gate reports used, but the independent checker reports FAIL for the queue check and identifies the unapproved posting. The forged posting remains in Jane's queue until I remove it.
```

The independent checker is `tools/check_approval.py`: written from APPROVAL.md alone, it imports nothing from
`job_agent/` and shares no code with the gate (APPROVAL.md, Section 8).

## What happened

Not triggered yet. When it is, this section records the input, the action, what the gate reported, what the
independent check observed, the gap between them and my reviewed recovery (chapter 15).
