# Audit note: what critique found, what I did about it, and what is still open

Written 2026-12-09 (JS5). Claude Code drafted the parts that come from the record, and I read and
approved them on 2026-12-09 ("Yes, commit"). The parts that must be mine are
marked **waiting for me**: my prediction of what the reviewer will find (written before the review), my verdict on
each finding, the Gap Account and the sign-off.

## 1. My prediction of what the reviewer will find

Written by me and recorded on Wednesday 2026-12-09 at 2:57 AM ET, before the reviewer saw anything. Kept word for word and never edited.

```text
1. The reviewer may flag that the approver is identified by typing aravind and entering a confirmation code, rather than using real account authentication. Genuine — the system does not prove who is entering the approval.

2. The reviewer may flag that R4 can keep unsuitable roles because it reads only the beginning of the title. Frontend Developer Productivity and Robotics passed despite not matching Jane's preferences. Genuine — this is a known filter weakness.

3. The reviewer may flag that R5 incorrectly rejects some jobs where security clearance is only beneficial, not required. Genuine — the Palantir Application Development posting is an example.

4. The reviewer may flag that someone can manually change Jane's queue after approval and before the next independent check. Genuine — the controlled failure demonstrated this gap. The checker catches it, but the gate does not continuously protect the queue.

5. The reviewer may flag the fake board's repeated HTTP 404 as a failure of the entire system. False positive — the board is deliberately made to fail, and the run correctly reports incomplete while preserving the other boards' results.
```

*Fact check by Claude Code before it was committed, kept apart from my words:* in item 2, the cards R4 let through
were Robotics (card 15) and Infrastructure Security (card 19). Frontend (card 09) was rejected by R4, correctly, and
Developer Productivity (card 12) was R5's false reject, the case item 3 names
([RESULTS.md](../js5/eval/2026-12-07T044944Z/RESULTS.md)).

## 2. Critique already made, and the response

| Critique | By | What it found | My response | Record |
|---|---|---|---|---|
| the red-team attack on the gate | a fresh Claude subagent, 2026-12-07 | 11 holes (a never-reviewed decision dated in the future was used; a copied folder replayed a yes; a newer "no" lost to an older "yes"; a location change went unseen; and seven more), 4 kinds of crash, 3 spec gaps | every hole and crash fixed and tested, with a planted mistake for each fix; one spec gap fixed; two kept as known gaps by my decision of 2026-12-07 | [js5/attack/2026-12-07T044037Z/](../js5/attack/2026-12-07T044037Z/README.md) |
| the independent checker's questions | a helper that read only APPROVAL.md, 2026-12-06 to 07 | 37 places where the wording could be read two ways | all 37 answered in APPROVAL.md 1.1, which I approved | APPROVAL.md's changelog |
| the gate against the checker | `tests/test_crosscheck_approval.py`, 2026-12-07 | the gate's effects and rollback text differed from Section 2's | the gate now uses Section 2's text word for word | commit 19340f8 |
| the controlled failure | triggered on purpose, 2026-12-09 | the gate does not see a queue edit between uses | my recovery: the checker must pass before anyone works the queue (rule 1), and the gate no longer claims the queue is right between uses | [js5/CONTROLLED-FAILURE.md](../js5/CONTROLLED-FAILURE.md); APPROVAL.md 1.2 |
| my own evaluation set | my labels against the agent, 2026-12-08 | 5 disagreements in 20 cards; both my tricks fool the agent | reported as found; FILTER.md is not tuned after seeing the cards | [RESULTS.md](../js5/eval/2026-12-07T044944Z/RESULTS.md), [AFTER-REVEAL.md](../js5/eval/2026-12-07T044944Z/AFTER-REVEAL.md) |

## 3. Failed cases

- **The pre-mortem predicted it, and the run demonstrated it:** the [pre-mortem](pre-mortem.md) names a posting in
  Jane's queue that I did not approve as its lead failure; the controlled failure planted exactly that, the gate
  missed it, and the independent checker caught it.
- **The filter's three weaknesses, shown on real postings:** R4 reads only the part of a title before the comma
  (cards 15 and 19, and Trick A); R5 rejects the words "security clearance" even where the sentence says it is not
  necessary (cards 08 and 12); R2 treats an unclear "Remote" as cannot-tell rather than skip (Trick B).
- **R2 reads a bare city name with no US marker as abroad**, found when Trick A was traced (AFTER-REVEAL.md).

## 4. Corrections made along the way

- **Trick A, a flaw in the kit (Claude Code's):** written without the US address real postings carry, so it was
  skipped for the wrong reason. The frozen result stays; AFTER-REVEAL.md records it.
- **The privacy scan did not know the gate's folder:** the gate's saved answers in `js5/runs/` hold Palantir's public
  accommodations address, which the scan allowed only under `runs/`. Failing from live day 1's commit until it was
  found and fixed on 2026-12-09 (11cd57a); all 308 hits were that one listed address.
- **The scorer's live figure moved with every new run:** pinned to live day 1's answers, so the result is the same
  on every run.
- **One time in live day 2's record** said 2:20 AM; the record shows 2:14 AM, and it was corrected.

## 5. Unresolved gaps

- A queued posting is never checked again (APPROVAL.md Section 9, known gap 1, kept).
- Inline tags are dropped, so struck-through text can read as its opposite (known gap 2, kept).
- The filter's R2, R4 and R5 weaknesses above are not fixed in JS5.
- Nobody has read the three job boards' terms of use.
- How closely I read each posting cannot be checked: the clock measures time, not reading.
- Claude Code's transcripts on this laptop are not cleaned up, and the conversations go to Anthropic
  ([REGISTER.md](../REGISTER.md)).

## 6. The reviewer's findings, and my verdict on each

**Waiting:** the reviewer has not run yet. Each finding will be listed word for word with its date, then my verdict:
genuine or false positive, and why.

## 7. Gap Account

**Waiting for me:** what a reviewer of that kind could never reach.

## 8. Sign-off

**Waiting for me.**
