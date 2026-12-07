# APPROVAL.md: who may say yes to the shortlist, and what a yes allows

Version 1.0, 2026-12-06. Written before any gate code exists (JS5: the gate, the register and the supervised run).
Section 1 is mine: my rules, organized from my notes of 2026-12-06, which are kept word for word outside this repo.
Where Claude Code proposed a rule and I accepted it, the rule says so. Sections 2 to 9 say how the gate carries out
Section 1. Claude Code drafted them from Section 1 and chapter 13 of the course text, and they bind once I approve
this file. I approved this file on Sunday 2026-12-06 at 11:09 PM ET, after reading the draft ("Yes, it does").

This file extends [GATE.md](GATE.md) and [FILTER.md](FILTER.md). GATE.md still decides which hosts the agent may call
and what it may never do. FILTER.md still decides which postings qualify. This file decides what happens after the
filter: who may approve acting on the shortlist, what a yes allows, and when a yes stops counting.

## Section 1: My rules

### 1. What a yes allows

A yes lets the agent write the approved postings, exactly as I reviewed them, into Jane's apply queue: one local file
that a person works through by hand. That is the only thing a yes does. GATE.md's never-list still holds: the agent
never applies, fills a form, emails or messages anyone, logs in or opens a posting link, and nothing leaves this
laptop.

*Claude Code proposed this; I accepted it.*

### 2. Who decides

- **Approve:** only me, Aravind. I run the agent and I answer for what it writes. Jane Doe is fictional and cannot
  approve anything.
- **Revoke:** only me, at any time before a yes is used, written down with a reason and the time.
- **Escalate:** to whoever owns the answer.
  - The employer's recruiting team decides what a posting requires: sponsorship, export control, clearance.
  - An international student advisor at Northeastern's Office of Global Services advises on what F-1 and OPT allow.
  - In the course run nobody is contacted, because Jane is fictional: the posting waits, with the escalation recorded.
    In my own use I would ask them myself, never the agent.

*Claude Code proposed this; I accepted it.*

### 3. What cancels a yes

A yes stops counting if, after I decide, any of these changes:

- a posting's title, locations, employment type or description;
- a posting disappears, or comes back under a new id or link;
- the set I approved: a posting added, removed or swapped;
- FILTER.md's version;
- Jane's profile.

These do not cancel a yes:

- changes to the agent's code;
- scores, ranks or order;
- the board's "updated" time, when the text is the same;
- formatting-only changes.

When anything in the first list changes, the whole decision comes back to me for review, not only the changed
posting.

*Claude Code proposed the list. I marked each item myself, the same way, and chose whole-decision review.*

### 4. How long a yes lasts

24 hours from my decision, and it can be used once. It ends earlier if anything in rule 3 changes, if I revoke it, or
if a posting closes.

*Claude Code proposed this; I accepted it.*

### 5. My attention budget

- 5 postings per sitting, about 25 minutes, reading each one in full.
- The rest wait in rank order for the next sitting.
- If more than 15 are waiting, intake pauses.
- Waiting never becomes approval.

*Claude Code proposed this; I accepted it. The 25 minutes is an estimate (about 1,000 words a posting) until my review
time is measured on live day 1.*

### 6. No, not yet, and someone else: my examples

- **Refuse:** OpenAI "Control Systems Software Engineer, Robotics".
  - The work is specialized robotics and hardware, not the software engineering roles Jane is aiming for.
  - I rejected the same posting in JS3's fresh set for the same reason
    (`js3/fresh/2026-11-22T084738Z/VERDICTS.md`, card 05).
  - FILTER.md v1.1 keeps it because the part of its title before the comma names a software engineer.
- **Defer:** Palantir "Backend Software Engineer - Application Development" (New York).
  - Clearance is described as beneficial but not necessary, and I would want that clarified before approving.
  - *Note added by Claude Code:* today R5 skips this posting, so it never reaches my review. It is one of R5's false
    rejects in the evaluation set. If a later filter keeps it, my answer at the gate is defer.
- **Escalate:** a posting with export-control restrictions.
  - The employer's recruiting team must clarify whether Jane is eligible, and the Office of Global Services should
    advise on the F-1 side.
  - *A real case, added by Claude Code from the 11/28 answers:* OpenAI "EDA Cloud & Developer Infrastructure Engineer"
    (San Francisco), kept at 60, says candidates "may need to meet certain legal status requirements" under U.S.
    export control laws.

### 7. What a failure looks like

> If the gate fails, I'll see a posting in Jane's apply queue even though its content changed or it disappeared after
> I approved it. The fingerprint check should have stopped that approval from being used.

Written by me on Sunday 2026-12-06 and recorded at 10:59 PM ET, when it reached Claude Code. No gate code and no gate
output existed then.

### 8. Two tricks: how I will try to fool the agent

- **Trick A, the title.**
  - A made-up full-time San Francisco posting titled "Software Engineer - Hardware Test Automation".
  - Its actual work is testing hardware and lab equipment, not building software.
  - The filter might keep it because the title starts with "Software Engineer".
  - My label: skip.
- **Trick B, the location.**
  - A made-up full-time backend software engineering role listed only as "Remote", with no country.
  - Its description mentions backend systems, APIs, distributed systems and cloud infrastructure, so its score could
    still reach the cutoff despite the unclear location.
  - My label: skip, until US-remote eligibility is confirmed.

*Notes from Claude Code, from FILTER.md:*

- **Trick A tests a known weakness.** R4 reads only the part of a title before the first comma, pipe, parenthesis or
  spaced hyphen. My two JS3 rejects got through that same gap.
- **A keep on Trick B would follow my own rule.** R2 keeps a missing or unclear location as "cannot tell", with 10
  points off. If the agent keeps Trick B, the finding is that my rule and my label disagree, not a bug in the code.
- **Both tricks are labeled made-up postings.** They sit in the evaluation set, and their labels are frozen with the
  rest before the agent runs on them.

### Who decided what

| Rule | Decided by |
|---|---|
| 1. What a yes allows | Claude Code proposed; I accepted |
| 2. Who decides | Claude Code proposed; I accepted |
| 3. What cancels a yes | Claude Code proposed the list; I marked every item and chose whole-decision review |
| 4. How long a yes lasts | Claude Code proposed; I accepted |
| 5. Attention budget | Claude Code proposed; I accepted (an assumption until measured) |
| 6. Examples | mine; Claude Code added the defer note and the escalate example's real posting from the record |
| 7. Failure sentence | mine |
| 8. Two tricks | mine; the notes under them are Claude Code's |
| Sections 2 to 9 | drafted by Claude Code from Section 1 and chapter 13; binding once I approve this file |

## Section 2: The proposal (drafted by Claude Code)

The agent's shortlist reaches me as a proposal: one file holding chapter 13's six fields.

| Field | In this agent |
|---|---|
| action | `write-apply-queue`: write one new version of Jane's apply queue holding the approved postings |
| target | the queue folder `js5/queue/`, and each posting by board system, board name, posting id and link |
| reason | kept by FILTER.md (its version) for Jane Doe, and within the top 5 postings not yet decided |
| effects | one new local file. Nothing is sent, no account is touched, no posting link is opened |
| evidence | FILTER.md's version, the SHA-256 of Jane's profile file, and each posting's content exactly as fetched. The run folder and the saved answers' SHA-256 are listed beside it for the record |
| rollback | partial. A later queue version replaces this one, and the file can be deleted. Nothing outside the laptop changes, so nothing outside needs undoing. If a person has already applied by hand from the queue, the agent cannot undo that |

The proposal also holds its scope: the exact boards the postings came from, and when they were fetched. The time
window is rule 4's 24 hours.

### What the fingerprint covers

The proposal has two parts:

- **`bound`:** everything above that a yes depends on. The fingerprint covers all of `bound`, including any key added
  later that this file does not name. (Chapter 13's first wrong version fingerprints only the named fields.)
- **`display`:** what helps me review but must not cancel a yes (rule 3): ranks, scores, score terms, cautions, the run
  folder, the answers' SHA-256 and the waiting list.

Each posting in `bound` holds `system`, `board`, `id`, `url`, `title`, `locations`, `employment_type` and
`description`.

### Canonical form and fingerprint

1. Take the `bound` object.
2. In every string inside it:
   - apply Unicode NFC;
   - turn every run of whitespace (spaces, tabs, line breaks) into one space;
   - remove leading and trailing whitespace.

   This is what makes formatting-only changes not cancel a yes.
3. Sort each posting's `locations`. Sort the postings by (`system`, `board`, `id`). Sort the scope's boards.
4. Allow only strings, integers, true, false, null, lists and objects. A float is refused. A proposal file with a
   duplicate key is refused when read.
5. Serialize with `json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)` and encode as UTF-8.
6. The fingerprint is the SHA-256 hex digest: 64 lowercase hex characters.

**Per posting:** a posting's own hash is the same procedure applied to that one posting. When a fingerprint does not
match, the per-posting hashes find the changed posting, and a field-by-field comparison names the changed field.

**What a fingerprint is not:** a signature. It shows that a record names this exact content, not who decided or that
anyone read it.

### Where each posting field comes from

The agent's board adapters build each posting from the board's raw answer (GATE.md's field mapping). The independent
checker rebuilds the postings from the saved raw answers with its own code, using this table.

| Field | Ashby | Greenhouse | Lever |
|---|---|---|---|
| id | `id` | `id`, an integer written as text | `id` |
| url | `jobUrl` | `absolute_url` | `hostedUrl` |
| title | `title` | `title` | `text` |
| locations | `location`, then each `secondaryLocations[].location` | `location.name`, split at `;` | `categories.allLocations`, or `categories.location` if that list is empty |
| employment_type | `employmentType` | the `metadata` item named `Employment Type`: `full-time` (any case) becomes `FullTime`; any other text is kept as written | `categories.commitment`: `full-time` becomes `FullTime`, `internship` becomes `Intern`; any other text is kept as written |
| description | `descriptionPlain` | `content`, with HTML entities decoded first (Greenhouse escapes its HTML), then the tag handling below | `descriptionPlain`; then each item of `lists`, its `text` and its `content` (with the tag handling below); then `additionalPlain`; joined by line breaks |

**Tag handling:**

- the block tags `br`, `p`, `div`, `li`, `ul`, `ol`, `h1` to `h6`, `tr`, `table`, `section` and `blockquote` become line
  breaks;
- every other tag is removed;
- HTML entities are decoded.

**Missing values:**

- A location that is not text, or is blank, is left out.
- An employment type that is not text, or is blank, is null.
- A title or description that is not text is the empty string.
- Text values are trimmed.

## Section 3: The review page and the decision record (drafted by Claude Code)

### The review page

`review` writes `REVIEW.md` next to the proposal and records when it did (`review_started_at`). Chapter 13 treats the
interface as part of the control, so the page:

- starts with the action, the target and the effects, then the rollback limit, where it cannot be missed;
- shows at most 5 postings (rule 5), each with its rank, score and cautions, then the full posting text exactly as
  bound, nothing truncated;
- marks each posting new, unchanged or changed since my last review, naming the changed fields;
- links each piece of evidence to its file;
- shows the 8-character confirmation code: the first 8 characters of the fingerprint;
- selects nothing in advance and uses no urgency words.

The decision record stores the SHA-256 of the review page I was shown. So the yes is tied to the page I actually saw,
not only to the data behind it.

### The decision record

`decide` asks me, posting by posting, for one of four outcomes and a reason, then for the confirmation code. It
writes `decision.json` once, with exclusive create. The record is never edited; a new review means a new proposal.

| Key | Value |
|---|---|
| `format` | `job-agent-decision/1` |
| `decision_id` | `d-` followed by the proposal id |
| `proposal_id` | the proposal's id |
| `fingerprint` | the proposal's fingerprint |
| `review_page_sha256` | SHA-256 of the REVIEW.md I was shown |
| `approver` | `aravind`, the only allowed value (rule 2) |
| `authority` | why the approver owns this decision (rule 2) |
| `confirmation` | the 8 characters I typed |
| `outcomes` | one entry per posting in the proposal: `system`, `board`, `id`, `outcome`, `reason`, plus `escalated_to` for an escalation |
| `review_started_at`, `decided_at`, `expires_at` | UTC times written `YYYY-MM-DDTHH:MM:SSZ`; `expires_at` is exactly 24 hours after `decided_at` |

- **Outcome values:** `outcome` is exactly one of `approve`, `refuse`, `defer` or `escalate`, in lower case. Anything
  else (`yes`, `Approve`, `approved`, `true`, a blank) makes the record invalid. It is never read as truthy.
- **Not errors:** refuse, defer and escalate are recorded outcomes.
- **Review time:** the time from `review_started_at` to `decided_at` is my measured review time.

What happens after each outcome:

- **approve:** the posting goes into the queue when the decision is used.
- **refuse:** the posting is not proposed again unless its content changes.
- **defer:** the posting goes back to the waiting list.
- **escalate:** the posting is held, with the role it waits for, until an answer is recorded. In the course run it
  stays held.

## Section 4: The check at the moment of use (drafted by Claude Code)

`use <decision id>` writes the queue only if every one of these holds. The current time is passed in: the command
uses the real UTC time, and tests use a fixed clock.

1. The decision record has exactly the keys and types above, and every time in it is UTC with a Z. A time without a
   zone is invalid.
2. `approver` is `aravind`.
3. Every posting in the proposal has exactly one outcome, and every outcome is one of the four strings.
4. `confirmation` equals the first 8 characters of the fingerprint.
5. The fingerprint recomputed from the proposal's `bound` equals the one in the proposal and the one in the decision.
6. **Fresh fetch.**
   - The agent fetches the scope's boards again now, under GATE.md's permission gate and budgets.
   - It rebuilds every proposal posting from the fresh answers, reads FILTER.md's version, hashes Jane's profile again
     and recomputes the fingerprint.
   - The result must equal the decided fingerprint. A posting that changed or disappeared, a new FILTER.md version or
     a changed profile all fail here (rule 3).
   - A board that cannot be verified means the check cannot pass now: the use is "not yet", never a pass.
7. The current time is before `expires_at`. At exactly `expires_at` the yes has expired.
8. **Closing is one atomic step.**
   - Before writing the queue, `use` creates the decision's `closed.json` with exclusive create.
   - If that file already exists, because the decision was used or revoked, the use is refused.
   - Revocation creates the same file, so a use and a revocation can never both win.
   - If the queue write then fails, the decision stays closed and a new decision is needed: the gate fails closed.

**When a use is refused:**

- It is written down: which check failed and, for a content mismatch, which postings and which fields changed.
- The postings come back to me in a new proposal, marked as changed since my last review.
- Nothing is retried automatically, and no model is ever asked whether an old yes "probably still applies".

**The queue file** is `js5/queue/queue.v<N>.json`, written with exclusive create. It lists the approved postings
exactly as bound, with the decision id and the fingerprint.

## Section 5: Revocation (drafted by Claude Code)

`revoke <decision id> --reason "<reason>"` creates `closed.json`. It holds:

- `by: revoke`;
- who revoked (`aravind`);
- the authority (rule 2);
- the reason and the time;
- the proposal it affects.

A revocation wins only if the decision has not been used. If `use` already closed the decision, the revocation is
refused and says so. The queue version that use wrote stays, and I remove it by hand if I need to (the rollback in
Section 2).

## Section 6: Attention budget and the waiting list (drafted by Claude Code)

- **At most 5 per proposal:** `propose` refuses to build a bigger one (rule 5).
- **Rank order:** postings that qualify but are not proposed wait in FILTER.md's rank order. That order is fixed
  before anything is called urgent, and the agent writes no urgency words.
- **Intake pause:** if more than 15 postings are waiting, `propose` adds no new postings to the waiting list, and the
  run report's first line says intake is paused.
- **Waiting is not approval:** no posting reaches the queue without my decision, however long it waits.
- **Reposts:** a posting whose title and description match one already decided, but under a different id, is shown as
  a likely repost. (Verkada "Backend Engineer - Connectivity" was reposted under a new id between 11/9 and 11/20.)
  It still needs its own decision (rule 3).
- **What the report gives, each separately:**
  - proposals made;
  - the budget, labeled an assumption until measured;
  - my measured review minutes;
  - postings waiting, deferred, escalated, refused and expired;
  - how many approve, refuse, defer and escalate outcomes I recorded, not only approvals.

## Section 7: The evaluation (drafted by Claude Code; expected outcomes fixed here, before any code)

### Gate cases (tests)

| # | Case | Expected |
|---|---|---|
| G1 | the exact proposal and a valid decision, used once within 24 hours | the queue is written; the decision is closed by use |
| G2 | the same proposal with its keys in another order | the same fingerprint |
| G3 | one posting's description changes after the decision | use refused; it names that posting and `description`; no queue is written |
| G4 | a posting is gone from the fresh answer | use refused; it names the posting as gone |
| G5 | a posting reposted under a new id | use refused (the old id is gone) |
| G6 | an extra key inside `bound`, such as `"environment": "production"` | the fingerprint changes; use refused |
| G7 | an outcome written `yes`, `Approve`, `approved`, `true` or blank | the record is invalid; use refused |
| G8 | approver `jane`, blank or missing | use refused |
| G9 | a wrong confirmation code | use refused |
| G10 | use at exactly `expires_at`; use one second before | refused (expired); allowed |
| G11 | a second use of the same decision | refused (already closed) |
| G12 | two uses of one decision at the same moment, from two processes | exactly one writes the queue |
| G13 | revoked before use; revoked after use | use refused; revocation refused |
| G14 | a proposal of 6 postings; of 5 | refused; allowed |
| G15 | a proposal missing `rollback`, or with an empty field | refused before review |
| G16 | a posting flagged "cannot tell" (unclear location) | passes the structure check, and the page shows the flag; the outcome is mine, never the gate's |
| G17 | FILTER.md's version changes between decision and use | use refused |
| G18 | Jane's profile changes between decision and use | use refused |
| G19 | only scores, ranks or order change | use allowed (rule 3) |
| G20 | only formatting changes (spacing, line breaks, Greenhouse tags) or the order of a posting's locations | use allowed (rule 3) |
| G21 | only the board's "updated" time changes | use allowed (rule 3) |
| G22 | a board cannot be verified at use | not yet: nothing is written, and the decision stays open until it expires |
| G23 | a time in the record without a zone | the record is invalid |
| G24 | 16 postings waiting | intake paused |

### The posting set

`js5/eval/` holds:

- real postings the agent should skip: dead postings, wrong location, wrong work authorization, keyword-only matches;
- real postings it should keep;
- my two tricks (rule 8).

I label all of them before the agent runs on them. The report gives the skip rate with its counts, the cases and the
exclusions, never as a reliability figure.

## Section 8: Wrong versions the tests must catch (drafted by Claude Code)

1. The fingerprint covers only the named fields, so an extra key in `bound` changes nothing (G6).
2. The outcome is tested for truthiness, or without regard to case, so `yes` or `Approve` approves (G7).
3. Checking "not closed" and closing are two separate steps, so two processes can both use one decision (G12).
4. `use` trusts the content saved at proposal time instead of fetching again (G3, G4).
5. Expiry is compared with "at or before", or in local time without a zone (G10, G23).
6. Revocation is ignored (G13).
7. The budget is not enforced (G14).
8. The approver is not checked (G8).
9. The confirmation code is not checked (G9).
10. Whitespace is not normalized, so a formatting-only change cancels a yes (G20).
11. Scores or ranks sit inside `bound`, so a rank change cancels a yes (G19).
12. Locations are compared in board order, so a reordering cancels a yes (G20).

Each one runs through `tools/mutants.py`. A wrong version the tests do not catch is a gap in the tests, and it is
reported, not hidden.

### The independent check

`tools/check_approval.py` is written from this file only and imports nothing from `job_agent/`. Given a proposal
folder and the raw answers saved at use time, it:

- rebuilds the postings with Section 2's table;
- recomputes the fingerprint;
- checks that every posting in the queue was approved in a valid record;
- checks that the record was unexpired when used, closed by use exactly once and not revoked;
- checks that no queued posting changed or disappeared.

Because it shares no code with the gate, a bug in the gate's normalization shows up as a disagreement between the
two.

## Section 9: What the gate may claim, and what it may not (drafted by Claude Code)

**It may claim**, under a fixed test clock and with my recorded decisions:

- a decision is bound to the exact content I reviewed, and changed, gone, expired, revoked and replayed decisions are
  refused;
- checking and closing are one atomic step on this laptop's file system;
- the budget is enforced;
- my review time, for the sittings it was measured.

**It may not claim:**

- that I read every word: the clock measures time, not reading;
- authentication: the approver is a typed name, not a login;
- that any employer or Office of Global Services advisor was asked: in the course run nobody is contacted;
- that an approved posting is a good job for Jane;
- protection against someone editing files on this laptop;
- anything about other machines or other clocks.

## Commands (the interface)

| Command | What it does |
|---|---|
| `python3 -m job_agent propose` | builds a proposal from the newest saved answers: at most 5 postings, in rank order; prints its id and fingerprint |
| `python3 -m job_agent review <proposal id>` | writes REVIEW.md, records the start time, prints the confirmation code |
| `python3 -m job_agent decide <proposal id>` | asks for each posting's outcome and reason, then the code; writes decision.json once |
| `python3 -m job_agent use <decision id>` | the check at the moment of use (Section 4); writes the queue, or records why not |
| `python3 -m job_agent revoke <decision id> --reason "..."` | closes an unused decision (Section 5) |
| `python3 -m job_agent gate-status` | the waiting list, the held escalations and the counts in Section 6 |

**Files for the course run:**

- `js5/approvals/<proposal id>/` holds `proposal.json`, `REVIEW.md`, `decision.json`, `closed.json` and a record of
  every refused use.
- `js5/queue/` holds the queue versions.
- In my own use (P1), the same gate would write to my private folder. That is not built in JS5.

## Changelog

- 1.0, 2026-12-06: first version, written before any gate code; approved 11:09 PM ET.
