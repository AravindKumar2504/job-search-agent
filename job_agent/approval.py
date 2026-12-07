"""The approval gate (JS5, APPROVAL.md v1.0).

The shortlist becomes a proposal. Only a recorded, unexpired, unused, unrevoked decision that still matches a fresh
fetch lets the agent write Jane's apply queue. Rule numbers in comments are APPROVAL.md Section 1; section numbers are
APPROVAL.md's. The gate never decides anything itself: it builds the proposal, shows it, records my decision and
refuses every use the rules do not allow. Refusals and "not yet" are recorded outcomes, not errors.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import evidence, fetch, filter_run, policy, providers
from . import gate as run_gate
from . import filter as flt
from .errors import BoardNoAnswer, BrokenInput, Redirected, Refused, Unverified

REPO = Path(__file__).resolve().parent.parent
APPROVALS = REPO / "js5" / "approvals"
QUEUE = REPO / "js5" / "queue"
RUNS = REPO / "runs"  # the agent's saved answers, which `propose` reads
USE_RUNS = REPO / "js5" / "runs"  # the fresh fetch at each use, kept apart from runs/ so JS3 and JS4 never read it
BOARDS = REPO / "boards.json"

APPROVER = "aravind"  # rule 2: the only allowed value
AUTHORITY = "I run this agent and answer for what it writes (APPROVAL.md, rule 2)"
BUDGET = 5  # rule 5: postings per proposal
WAIT_LIMIT = 15  # rule 5: more than this many waiting pauses intake
LIFETIME = timedelta(hours=24)  # rule 4
OUTCOMES = ("approve", "refuse", "defer", "escalate")
SIX = ("action", "target", "reason", "effects", "evidence", "rollback")
POSTING_KEYS = ("system", "board", "id", "url", "title", "locations", "employment_type", "description")
PROPOSAL_FORMAT = "job-agent-proposal/1"
DECISION_FORMAT = "job-agent-decision/1"
QUEUE_FORMAT = "job-agent-queue/1"
ACTION = "write-apply-queue"
EFFECTS = "one new local file in js5/queue/; nothing is sent, no account is touched, no posting link is opened"
ROLLBACK = ("partial: a later queue version replaces this one and the file can be deleted; nothing outside the laptop "
            "changes, so nothing outside needs undoing; if a person has already applied by hand from the queue, the "
            "agent cannot undo that")
DECISION_KEYS = ("format", "decision_id", "proposal_id", "fingerprint", "review_page_sha256", "approver", "authority",
                 "confirmation", "outcomes", "review_started_at", "decided_at", "expires_at")
TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
_UTC_TEXT = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_QUEUE_NAME = re.compile(r"queue\.v(\d+)\.json")


# ---------------------------------------------------------------- times (Section 3: UTC, written with a Z)

def utc_text(moment: datetime) -> str:
    if not isinstance(moment, datetime) or moment.tzinfo is None:
        raise BrokenInput("a time without a zone is never written (APPROVAL.md, Section 3)")
    return moment.astimezone(timezone.utc).strftime(TIME_FORMAT)


def parse_utc(text) -> datetime:
    if not isinstance(text, str) or not _UTC_TEXT.fullmatch(text):
        raise BrokenInput(f"{text!r} is not a UTC time written YYYY-MM-DDTHH:MM:SSZ")
    return datetime.strptime(text, TIME_FORMAT).replace(tzinfo=timezone.utc)


def _seconds(moment: datetime) -> datetime:
    return moment.astimezone(timezone.utc).replace(microsecond=0)


def expired(decision: dict, now: datetime) -> bool:
    """Rule 4: a yes lasts until expires_at, and at exactly expires_at it has expired (G10). The one place this is decided."""
    return not now < parse_utc(decision["expires_at"])


# ---------------------------------------------------------------- canonical form and fingerprint (Section 2)

def _clean(value):
    """Every string NFC with its whitespace runs made one space and trimmed; only JSON's exact types allowed."""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        raise BrokenInput("a float is not allowed in a proposal's bound part (APPROVAL.md, Section 2)")
    if isinstance(value, str):
        return " ".join(unicodedata.normalize("NFC", value).split())
    if isinstance(value, list):
        return [_clean(item) for item in value]
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise BrokenInput("an object key that is not text is not allowed in a proposal")
            clean_key = _clean(key)
            if clean_key in out:
                raise BrokenInput(f"two keys become the same after normalizing: {clean_key!r}")
            out[clean_key] = _clean(item)
        return out
    raise BrokenInput(f"a {type(value).__name__} is not allowed in a proposal's bound part")


def _sort_key(value) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=True)


def _shape(bound: dict) -> dict:
    """The cleaned bound part with each posting's locations, the postings and the scope's boards sorted."""
    value = _clean(bound)
    target = value.get("target") if isinstance(value, dict) else None
    if isinstance(target, dict) and isinstance(target.get("postings"), list):
        for posting in target["postings"]:
            if isinstance(posting, dict) and isinstance(posting.get("locations"), list):
                posting["locations"] = sorted(posting["locations"], key=_sort_key)
        target["postings"] = sorted(target["postings"], key=_posting_order)
    scope = value.get("scope") if isinstance(value, dict) else None
    if isinstance(scope, dict) and isinstance(scope.get("boards"), list):
        scope["boards"] = sorted(scope["boards"], key=_sort_key)
    return value


def _posting_order(posting) -> tuple:
    if not isinstance(posting, dict):
        return ("", "", _sort_key(posting))
    return tuple(str(posting.get(k)) for k in ("system", "board", "id"))


def canonical(bound: dict) -> bytes:
    shaped = _shape(bound)
    return json.dumps(shaped, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def fingerprint(bound: dict) -> str:
    """SHA-256 of the whole bound part: every key in it counts, named here or not (chapter 13's first wrong version)."""
    return hashlib.sha256(canonical(bound)).hexdigest()


def posting_hash(posting: dict) -> str:
    one = _clean(posting)
    if isinstance(one, dict) and isinstance(one.get("locations"), list):
        one["locations"] = sorted(one["locations"], key=_sort_key)
    return hashlib.sha256(json.dumps(one, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
                          .encode("utf-8")).hexdigest()


def posting_key(posting: dict) -> str:
    return f"{posting.get('system')}:{posting.get('board')}:{posting.get('id')}"


def bound_posting(system: str, board: str, posting: dict) -> dict:
    """One posting in the bound fields, from the board adapter's output (Section 2's table and missing values)."""
    def text(value):
        return value.strip() if isinstance(value, str) else ""
    kind = posting.get("employmentType")
    url = posting.get("jobUrl")
    return {"system": system, "board": board, "id": text(posting.get("id")),
            "url": url.strip() if isinstance(url, str) and url.strip() else None,
            "title": text(posting.get("title")),
            "locations": [t.strip() for t in flt._location_texts(posting)],
            "employment_type": kind.strip() if isinstance(kind, str) and kind.strip() else None,
            "description": text(posting.get("descriptionPlain"))}


# ---------------------------------------------------------------- files

def _no_duplicates(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise BrokenInput(f"the file has the key {key!r} twice (APPROVAL.md, Section 2)")
        seen[key] = value
    return seen


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=_no_duplicates)


def _encode(data) -> bytes:
    return (json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def _create_exclusive(path: Path, data) -> None:
    """Write a new file, or raise FileExistsError: an existing file is never replaced."""
    payload = data if isinstance(data, bytes) else _encode(data)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(payload)
    except BaseException:
        Path(path).unlink(missing_ok=True)
        raise


def gate_files(repo: Path = REPO) -> policy.Files:
    """APPROVAL.md, Commands: the gate writes only its approvals, the queue and the use-time fetch in js5/runs/."""
    return policy.Files(repo, write_roots=["js5/approvals", "js5/queue", "js5/runs"],
                        read_roots=["js5", "runs", "persona", "boards.json", "FILTER.md"])


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ---------------------------------------------------------------- the proposal (Section 2)

def new_proposal(postings: list, *, filter_version: str, profile_sha256: str, answers_from: dict, now: datetime,
                 display: dict = None, budget: int = BUDGET) -> dict:
    """A proposal from already-built bound postings. Refused if it breaks the shape or the budget (G14, G15)."""
    boards = sorted({f"{p['system']}:{p['board']}" for p in postings if isinstance(p, dict)})
    bound = {
        "action": ACTION,
        "target": {"queue": "js5/queue", "postings": copy.deepcopy(postings)},
        "reason": f"kept by FILTER.md {filter_version} for Jane Doe (fictional), and within the top {budget} "
                  "postings not yet decided",
        "effects": EFFECTS,
        "evidence": {"filter_version": filter_version, "profile_sha256": profile_sha256},
        "rollback": ROLLBACK,
        "scope": {"boards": boards, "answers_from": dict(answers_from)},
    }
    started = _seconds(now)
    proposal = {"format": PROPOSAL_FORMAT, "proposal_id": "p-" + evidence.run_id_for(started),
                "created_at": utc_text(started), "bound": bound, "display": display or {},
                "fingerprint": fingerprint(bound),
                "posting_hashes": {posting_key(p): posting_hash(p) for p in postings}}
    problems = proposal_problems(proposal, budget=budget)
    if problems:
        raise Refused("refused: the proposal breaks APPROVAL.md: " + "; ".join(problems))
    return proposal


def _meaningful(value) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (dict, list)):
        return bool(value)
    return value is not None and value is not False


def proposal_problems(proposal, budget: int = BUDGET) -> list:
    """Why a proposal cannot be reviewed: a missing or empty field, a broken posting, the budget, a bad fingerprint."""
    if not isinstance(proposal, dict) or not isinstance(proposal.get("bound"), dict):
        return ["the proposal has no bound part"]
    bound, problems = proposal["bound"], []
    for field in SIX:
        if not _meaningful(bound.get(field)):
            problems.append(f"the {field} field is missing or empty")
    target = bound.get("target") if isinstance(bound.get("target"), dict) else {}
    postings = target.get("postings")
    if not isinstance(postings, list) or not postings:
        problems.append("the target names no postings")
        postings = []
    elif len(postings) > budget:
        problems.append(f"{len(postings)} postings is over the attention budget of {budget} (rule 5)")
    keys = []
    for index, posting in enumerate(postings):
        if not isinstance(posting, dict) or set(posting) - set(POSTING_KEYS) or not all(
                k in posting for k in POSTING_KEYS):
            problems.append(f"posting {index + 1} does not have exactly the fields {', '.join(POSTING_KEYS)}")
            continue
        if not all(isinstance(posting[k], str) and posting[k].strip() for k in ("system", "board", "id")):
            problems.append(f"posting {index + 1} has no system, board or id")
        if not isinstance(posting["locations"], list) or not all(isinstance(t, str) for t in posting["locations"]):
            problems.append(f"posting {index + 1}'s locations are not a list of text")
        keys.append(posting_key(posting))
    if len(keys) != len(set(keys)):
        problems.append("the same posting is named twice")
    scope = bound.get("scope")
    if not isinstance(scope, dict) or not isinstance(scope.get("boards"), list) or not scope["boards"]:
        problems.append("the scope names no boards")
    try:
        computed = fingerprint(bound)
    except BrokenInput as exc:
        problems.append(str(exc))
        computed = None
    if computed is not None and proposal.get("fingerprint") != computed:
        problems.append("the stored fingerprint does not match the bound part")
    return problems


def save_proposal(proposal: dict, approvals_root: Path = APPROVALS) -> Path:
    folder = Path(approvals_root) / proposal["proposal_id"]
    try:
        folder.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        raise Refused(f"refused: {folder} already exists, and a proposal is never overwritten") from None
    _create_exclusive(folder / "proposal.json", proposal)
    return folder


def load_proposal(folder: Path) -> dict:
    proposal = read_json(Path(folder) / "proposal.json")
    problems = proposal_problems(proposal)
    if problems:
        raise Refused(f"refused: {Path(folder).name} is not a valid proposal: " + "; ".join(problems))
    return proposal


# ---------------------------------------------------------------- what the filter offers today

def current_shortlist(runs_root: Path = RUNS, boards_path: Path = BOARDS, rules_path: Path = flt.FILTER_MD,
                      profile_path: Path = flt.JANE) -> dict:
    """FILTER.md's shortlist on the newest saved answers, with each posting in the bound fields."""
    rules = flt.load_rules(rules_path)
    profile = flt.load_profile(profile_path)
    flt.check_profile(profile)
    boards = json.loads(Path(boards_path).read_text(encoding="utf-8"))["boards"]
    sources = filter_run.newest_answers(runs_root, boards)
    records, postings = [], {}
    for source in sources:
        if source["run"] is None:
            continue
        for raw in providers.read(source["system"], 200, source.pop("body")):
            record = flt.judge(raw, profile, rules, board=source["key"])
            built = bound_posting(source["system"], source["name"], raw)
            record["_key"] = posting_key(built)
            records.append(record)
            postings[record["_key"]] = built
    return {"rules": rules, "filter_version": rules["version"], "profile_sha256": sha256_file(profile_path),
            "sources": [{k: v for k, v in s.items() if k != "body"} for s in sources], "records": records,
            "chosen": flt.shortlist(records, rules), "postings": postings}


# ---------------------------------------------------------------- history, the waiting list (Section 6)

def history(approvals_root: Path = APPROVALS) -> list:
    """Every saved proposal with its review, decision and closing, oldest first."""
    entries = []
    root = Path(approvals_root)
    for folder in sorted(p for p in root.iterdir() if p.is_dir()) if root.exists() else []:
        if not (folder / "proposal.json").exists():
            continue
        entry = {"folder": folder, "proposal": read_json(folder / "proposal.json")}
        for name in ("review", "decision", "closed", "queue-written"):
            path = folder / f"{name}.json"
            entry[name] = read_json(path) if path.exists() else None
        entries.append(entry)
    return entries


WAITS_AGAIN = ("deferred", "expired", "revoked", "returned")  # statuses whose postings go back to the waiting list


def statuses(entries: list, now: datetime) -> dict:
    """The latest status of each posting key from the valid recorded decisions (Section 3, what happens after each).
    An invalid record is not a decision, so its postings count as undecided."""
    found = {}
    decided = [e for e in entries if e.get("decision") and not decision_problems(e["decision"], e["proposal"])]
    for entry in sorted(decided, key=lambda e: e["decision"]["decided_at"]):
        decision, closed = entry["decision"], entry.get("closed") or {}
        hashes = entry["proposal"].get("posting_hashes", {})
        ended = expired(decision, now)
        for outcome in decision["outcomes"]:
            key = f"{outcome['system']}:{outcome['board']}:{outcome['id']}"
            kind = outcome["outcome"]
            if closed.get("by") == "cancel":
                status = "returned"  # rule 3: a change cancelled the yes, and the whole decision comes back
            elif closed.get("by") == "revoke":
                status = "revoked"  # the decision was taken back unused: every posting in it comes back
            elif kind == "approve":
                status = "queued" if closed.get("by") == "use" else "expired" if ended else "pending"
            else:
                status = {"refuse": "refused", "defer": "deferred", "escalate": "held"}[kind]
            found[key] = {"status": status, "content": hashes.get(key), "decision_id": decision["decision_id"],
                          "escalated_to": outcome.get("escalated_to")}
    return found


def waiting_pool(current: dict, entries: list, now: datetime) -> tuple:
    """The postings waiting for a decision, in FILTER.md's rank order, and whether intake is paused (rule 5).

    The waiting list is what earlier proposals put on it (proposed or listed as waiting). If more than 15 postings are
    on it, intake pauses: postings the gate has never shown wait outside the list until it shrinks."""
    known = statuses(entries, now)
    seen_before = set()
    for entry in entries:
        seen_before.update(posting_key(p) for p in entry["proposal"]["bound"]["target"]["postings"])
        seen_before.update(entry["proposal"].get("display", {}).get("waiting", []))
    by_key = {r["_key"]: r for r in current["records"]}
    pool = {}
    for record in current["chosen"]["top"]:
        pool[record["_key"]] = record
    for key, status in known.items():  # postings that wait again stay in the pool even after leaving the top 10
        record = by_key.get(key)
        if status["status"] in WAITS_AGAIN and key not in pool and record and record["fate"] == "kept":
            pool[key] = record
    waiting = []
    for key, record in pool.items():
        status = known.get(key)
        if status and status["status"] in ("queued", "held", "pending"):
            continue
        if status and status["status"] == "refused" and status["content"] == posting_hash(current["postings"][key]):
            continue  # refused, and its content has not changed since
        waiting.append(record)
    waiting.sort(key=flt._order)
    listed = [r for r in waiting if r["_key"] in seen_before]  # already on the waiting list from earlier proposals
    paused = len(listed) > WAIT_LIMIT
    if paused:  # intake paused: no new posting joins the waiting list (Section 6)
        waiting = listed
    return waiting, paused


def propose(now: datetime, *, current: dict = None, approvals_root: Path = APPROVALS, budget: int = BUDGET) -> dict:
    """Build and save the next proposal: at most 5 postings, in rank order; the rest wait (Section 6)."""
    current = current or current_shortlist()
    entries = history(approvals_root)
    waiting, paused = waiting_pool(current, entries, now)
    chosen, rest = waiting[:budget], waiting[budget:]
    if not chosen:  # nothing waits: no proposal is made, and that is not an error
        return {"folder": None, "proposal": None, "waiting": 0, "intake_paused": paused}
    previous = _previous_postings(entries)
    display = {
        "budget": budget, "budget_note": "rule 5; 25 minutes is an estimate until review time is measured",
        "intake_paused": paused, "waiting": [r["_key"] for r in rest],
        "waiting_titles": [{"key": r["_key"], "title": r["title"], "score": r["score"]} for r in rest],
        "postings": [{"key": r["_key"], "rank": i + 1, "score": r["score"], "score_terms": r.get("score_terms"),
                      "cautions": r.get("cautions"), "flags": r.get("flags"), "publishedAt": r.get("publishedAt"),
                      "since_last_review": _since(current["postings"][r["_key"]], previous)}
                     for i, r in enumerate(chosen)],
        "sources": [{"board": f"{s['system']}:{s['name']}", "run": s.get("run"), "file": s.get("file"),
                     "sha256": s.get("sha256")} for s in current["sources"] if s.get("run")],
        "likely_reposts": _reposts([current["postings"][r["_key"]] for r in chosen], previous),
    }
    postings = [current["postings"][r["_key"]] for r in chosen]
    answers_from = {f"{s['system']}:{s['name']}": s["run"] for s in current["sources"] if s.get("run")
                    and any(p["system"] == s["system"] and p["board"] == s["name"] for p in postings)}
    proposal = new_proposal(postings, filter_version=current["filter_version"],
                            profile_sha256=current["profile_sha256"], answers_from=answers_from, now=now,
                            display=display, budget=budget)
    folder = save_proposal(proposal, approvals_root)
    return {"folder": folder, "proposal": proposal, "waiting": len(rest), "intake_paused": paused}


def _previous_postings(entries: list) -> dict:
    found = {}
    for entry in entries:
        if entry.get("review"):  # only what I was actually shown counts as reviewed
            for posting in entry["proposal"]["bound"]["target"]["postings"]:
                found[posting_key(posting)] = posting
    return found


def _since(posting: dict, previous: dict) -> dict:
    old = previous.get(posting_key(posting))
    if old is None:
        return {"status": "new"}
    changed = changed_fields(old, posting)
    return {"status": "changed", "fields": changed} if changed else {"status": "unchanged"}


def changed_fields(old: dict, new: dict) -> list:
    a, b = _clean(old), _clean(new)
    for one in (a, b):
        if isinstance(one.get("locations"), list):
            one["locations"] = sorted(one["locations"], key=_sort_key)
    return [k for k in POSTING_KEYS if a.get(k) != b.get(k)]


def _reposts(postings: list, previous: dict) -> list:
    found = []
    for posting in postings:
        for key, old in previous.items():
            if key != posting_key(posting) and old["board"] == posting["board"] and \
                    _clean(old["title"]) == _clean(posting["title"]) and \
                    _clean(old["description"]) == _clean(posting["description"]):
                found.append({"posting": posting_key(posting), "likely_repost_of": key})
    return found


# ---------------------------------------------------------------- the review page (Section 3)

def _link(target, folder) -> str:
    """A Markdown link from the review page's folder to a file named relative to the repo (Section 3: evidence links)."""
    if not target:
        return "(no file)"
    if folder is None:
        return f"`{target}`"
    path = Path(target) if Path(target).is_absolute() else REPO / target
    return f"[{target}]({os.path.relpath(path, Path(folder).resolve())})"


def review_page(proposal: dict, folder: Path = None) -> str:
    bound, display = proposal["bound"], proposal.get("display", {})
    sources = display.get("sources", [])
    evidence = [f"- **Evidence:** {_link('FILTER.md', folder)} version {bound['evidence']['filter_version']}; "
                f"{_link(str(flt.JANE.relative_to(REPO)), folder)} (Jane Doe, fictional), SHA-256 "
                f"`{bound['evidence']['profile_sha256']}`; the saved answers the postings come from:"]
    evidence += [f"  - `{s['board']}`, run `{s['run']}`: {_link(s.get('file'), folder)}, SHA-256 `{s.get('sha256')}`"
                 for s in sources] or ["  - " + ", ".join(f"`{b}` (run `{r}`)" for b, r in
                                                          sorted(bound["scope"]["answers_from"].items()))]
    shown = {d["key"]: d for d in display.get("postings", [])}
    lines = [f"# Review: proposal {proposal['proposal_id']}", "",
             f"- **Action:** `{bound['action']}`: write one new version of Jane's apply queue holding the postings "
             "you approve. Nothing else happens.",
             f"- **Target:** `{bound['target']['queue']}/` and the {len(bound['target']['postings'])} postings below.",
             f"- **Effects:** {bound['effects']}.",
             f"- **Rollback limit:** {bound['rollback']}.",
             f"- **Confirmation code:** `{proposal['fingerprint'][:8]}` (the first 8 characters of the fingerprint "
             f"`{proposal['fingerprint']}`).",
             "- **Decide each posting:** approve, refuse, defer or escalate. Nothing is selected for you, and a "
             "posting you do not decide is not approved.",
             *evidence,
             f"- **Waiting after this review:** {len(display.get('waiting', []))} postings (listed at the end). Intake "
             + ("is PAUSED: more than 15 postings are waiting (rule 5)." if display.get("intake_paused")
                else "is open."), ""]
    for repost in display.get("likely_reposts", []):
        lines.append(f"- **Likely repost:** `{repost['posting']}` has the same title and description as "
                     f"`{repost['likely_repost_of']}`. It still needs its own decision (rule 3).")
    for number, posting in enumerate(sorted(bound["target"]["postings"],
                                            key=lambda p: shown.get(posting_key(p), {}).get("rank", 99)), 1):
        info = shown.get(posting_key(posting), {})
        since = info.get("since_last_review", {})
        status = since.get("status", "new")
        if status == "changed":
            status += ": " + ", ".join(since.get("fields", []))
        cautions = info.get("cautions") or []
        flags = info.get("flags") or []
        lines += ["", "---", "", f"## {number}. {posting['title'] or '(no title)'}", "",
                  f"- **Posting:** `{posting_key(posting)}`",
                  f"- **Since your last review:** {status}",
                  f"- **Rank and score:** rank {info.get('rank', '?')}; score {info.get('score', '?')}",
                  "- **Cautions:** " + ("; ".join(str(c) for c in cautions) if cautions else "none"),
                  "- **Flags:** " + ("; ".join(f"{f.get('rule')}: {f.get('why')}" for f in flags) if flags
                                     else "none"),
                  "- **Locations:** " + ("; ".join(posting["locations"]) if posting["locations"] else "(none given)"),
                  f"- **Employment type:** {posting['employment_type'] or '(not stated)'}",
                  f"- **Link (the agent never opens it):** {posting['url'] or '(none)'}", "",
                  "Full posting text, exactly as bound:", ""]
        lines += [("> " + line) if line.strip() else ">" for line in (posting["description"] or "(empty)").split("\n")]
    if display.get("waiting_titles"):
        lines += ["", "---", "", "## Waiting (not in this review), in rank order", "", "| Rank | Posting | Score |",
                  "|---|---|---|"]
        offset = len(bound["target"]["postings"])
        lines += [f"| {offset + i + 1} | {w['title']} (`{w['key']}`) | {w['score']} |"
                  for i, w in enumerate(display["waiting_titles"])]
    return "\n".join(lines) + "\n"


def review(folder: Path, now: datetime) -> dict:
    """Write REVIEW.md once and record when it was shown; the decision is tied to this page (Section 3)."""
    folder = Path(folder)
    proposal = load_proposal(folder)
    page = review_page(proposal, folder).encode("utf-8")
    try:
        _create_exclusive(folder / "REVIEW.md", page)
    except FileExistsError:
        raise Refused(f"refused: {folder.name} was already reviewed; open its REVIEW.md") from None
    record = {"proposal_id": proposal["proposal_id"], "fingerprint": proposal["fingerprint"],
              "review_page_sha256": hashlib.sha256(page).hexdigest(), "review_started_at": utc_text(_seconds(now))}
    _create_exclusive(folder / "review.json", record)
    return {"page": folder / "REVIEW.md", "code": proposal["fingerprint"][:8], "record": record}


# ---------------------------------------------------------------- the decision record (Section 3)

def decision_problems(decision, proposal: dict) -> list:
    """Every way a decision record breaks Section 3. An outcome is never read as truthy (G7)."""
    if not isinstance(decision, dict):
        return ["the decision record is not an object"]
    problems = []
    if set(decision) != set(DECISION_KEYS):
        missing = [k for k in DECISION_KEYS if k not in decision]
        extra = sorted(set(decision) - set(DECISION_KEYS))
        problems.append("the record's keys are wrong" + (f"; missing {missing}" if missing else "")
                        + (f"; extra {extra}" if extra else ""))
    if decision.get("format") != DECISION_FORMAT:
        problems.append(f"the format is not {DECISION_FORMAT}")
    if decision.get("proposal_id") != proposal.get("proposal_id") or \
            decision.get("decision_id") != "d-" + str(proposal.get("proposal_id")):
        problems.append("the decision does not name this proposal")
    recorded = decision.get("fingerprint")
    if not isinstance(recorded, str) or recorded != proposal.get("fingerprint"):
        problems.append("the decision's fingerprint is not the proposal's")
    if not isinstance(decision.get("review_page_sha256"), str) or not _HEX64.fullmatch(decision["review_page_sha256"]):
        problems.append("the review page's SHA-256 is missing")
    if not (isinstance(decision.get("approver"), str) and decision["approver"] == APPROVER):
        problems.append(f"the approver is not {APPROVER!r} (rule 2)")
    if not (isinstance(decision.get("authority"), str) and decision["authority"].strip()):
        problems.append("the authority is missing")
    if not (isinstance(decision.get("confirmation"), str) and isinstance(proposal.get("fingerprint"), str)
            and decision["confirmation"] == proposal["fingerprint"][:8]):
        problems.append("the confirmation code is not the first 8 characters of the fingerprint")
    problems += _outcome_problems(decision.get("outcomes"), proposal)
    times = {}
    for name in ("review_started_at", "decided_at", "expires_at"):
        try:
            times[name] = parse_utc(decision.get(name))
        except BrokenInput as exc:
            problems.append(f"{name}: {exc}")
    if len(times) == 3:
        if times["expires_at"] != times["decided_at"] + LIFETIME:
            problems.append("expires_at is not exactly 24 hours after decided_at (rule 4)")
        if times["review_started_at"] > times["decided_at"]:
            problems.append("the decision is dated before the review started")
    return problems


def _outcome_problems(outcomes, proposal: dict) -> list:
    if not isinstance(outcomes, list):
        return ["the outcomes are not a list"]
    problems, seen = [], []
    for index, outcome in enumerate(outcomes):
        where = f"outcome {index + 1}"
        if not isinstance(outcome, dict):
            problems.append(f"{where} is not an object")
            continue
        kind = outcome.get("outcome")
        if not (isinstance(kind, str) and kind in OUTCOMES):
            problems.append(f"{where}: {kind!r} is not one of {', '.join(OUTCOMES)}")
        allowed = {"system", "board", "id", "outcome", "reason"} | ({"escalated_to"} if kind == "escalate" else set())
        if set(outcome) != allowed:
            problems.append(f"{where} does not have exactly the keys {', '.join(sorted(allowed))}")
        if not (isinstance(outcome.get("reason"), str) and outcome["reason"].strip()):
            problems.append(f"{where} has no reason")
        if kind == "escalate" and not (isinstance(outcome.get("escalated_to"), str) and outcome["escalated_to"].strip()):
            problems.append(f"{where} escalates to no one")
        seen.append(f"{outcome.get('system')}:{outcome.get('board')}:{outcome.get('id')}")
    expected = [posting_key(p) for p in proposal["bound"]["target"]["postings"]]
    if sorted(seen) != sorted(expected) or len(seen) != len(set(seen)):
        problems.append("the outcomes do not name every posting in the proposal exactly once")
    return problems


def decide(folder: Path, outcomes: list, *, confirmation: str, approver: str, now: datetime) -> dict:
    """Record my decision once. Refused if the record would break Section 3 or the page changed since review."""
    folder = Path(folder)
    proposal = load_proposal(folder)
    review_path = folder / "review.json"
    if not review_path.exists():
        raise Refused("refused: review the proposal first (`review`); a decision is tied to the page I saw")
    shown = read_json(review_path)
    if sha256_file(folder / "REVIEW.md") != shown["review_page_sha256"]:
        raise Refused("refused: REVIEW.md changed after it was shown; the decision must match the page I read")
    decided = _seconds(now)
    decision = {"format": DECISION_FORMAT, "decision_id": "d-" + proposal["proposal_id"],
                "proposal_id": proposal["proposal_id"], "fingerprint": proposal["fingerprint"],
                "review_page_sha256": shown["review_page_sha256"], "approver": approver, "authority": AUTHORITY,
                "confirmation": confirmation, "outcomes": outcomes, "review_started_at": shown["review_started_at"],
                "decided_at": utc_text(decided), "expires_at": utc_text(decided + LIFETIME)}
    problems = decision_problems(decision, proposal)
    if problems:
        raise Refused("refused: the decision was not recorded: " + "; ".join(problems))
    try:
        _create_exclusive(folder / "decision.json", decision)
    except FileExistsError:
        raise Refused(f"refused: {folder.name} already has a decision; a new review means a new proposal") from None
    started = parse_utc(decision["review_started_at"])
    return {"decision": decision, "review_seconds": int((decided - started).total_seconds())}


# ---------------------------------------------------------------- the check at the moment of use (Section 4)

def fetch_fresh(boards: list, now: datetime, *, runs_root: Path = USE_RUNS, get=fetch.get_board, files=None,
                rules_path: Path = flt.FILTER_MD, profile_path: Path = flt.JANE) -> dict:
    """Fetch the scope's boards again now, under GATE.md's permission gate, and rebuild their postings."""
    files = files or gate_files()
    limits = run_gate.Budgets()  # GATE.md's budgets hold here too: one request per board, at most one run's worth
    if len(boards) > min(limits.boards, limits.requests):
        raise Refused(f"refused: {len(boards)} boards is over GATE.md's budget for one run")
    run_dir = files.check_write(Path(runs_root) / (evidence.run_id_for(_seconds(now)) + "-gate-use"))
    try:
        run_dir.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        raise Refused(f"refused: {files.shown(run_dir)} already exists, and a saved run is never overwritten") from None
    from .loop import _save_answer  # the same layout as every other run: attempt-1.json.gz with its meta file
    fresh = {"postings": {}, "unverified": [], "sources": [], "run_dir": files.shown(run_dir),
             "filter_version": flt.load_rules(rules_path)["version"], "profile_sha256": sha256_file(profile_path)}
    for entry in boards:
        system, name = entry.split(":", 1)
        folder = files.check_write(run_dir / "boards" / f"{system}-{name}")
        folder.mkdir(parents=True, exist_ok=False)
        try:
            response = get(providers.board_url(system, name))
        except (BoardNoAnswer, Redirected) as exc:
            fresh["unverified"].append({"board": entry, "why": str(exc)})
            continue
        saved = _save_answer(files, folder, 1, False, response, "live: the approval gate's fresh fetch at use")
        fresh["sources"].append({"board": entry, "status": response.status, "sha256": saved["sha256"],
                                 "file": files.shown(folder / saved["file"])})
        try:
            postings = providers.read(system, response.status, response.body)
        except Unverified as exc:
            fresh["unverified"].append({"board": entry, "why": str(exc)})
            continue
        for raw in postings:
            built = bound_posting(system, name, raw)
            fresh["postings"][posting_key(built)] = built
    return fresh


def rebuild_bound(bound: dict, fresh: dict) -> dict:
    """The proposal's bound part with every posting, FILTER.md's version and the profile hash taken fresh."""
    rebuilt = copy.deepcopy(bound)
    postings = []
    for posting in bound["target"]["postings"]:
        now_posting = fresh["postings"].get(posting_key(posting))
        postings.append(copy.deepcopy(now_posting) if now_posting is not None else
                        {"system": posting["system"], "board": posting["board"], "id": posting["id"], "gone": True})
    rebuilt["target"]["postings"] = postings
    rebuilt["evidence"]["filter_version"] = fresh["filter_version"]
    rebuilt["evidence"]["profile_sha256"] = fresh["profile_sha256"]
    return rebuilt


def differences(bound: dict, rebuilt: dict) -> list:
    """What changed between the decided bound part and the fresh one, posting by posting and field by field."""
    found = []
    old = {posting_key(p): p for p in bound["target"]["postings"]}
    for posting in rebuilt["target"]["postings"]:
        key = posting_key(posting)
        if posting.get("gone"):
            found.append({"posting": key, "change": "gone from the board's answer (or reposted under a new id)"})
            continue
        fields = changed_fields(old[key], posting)
        if fields:
            found.append({"posting": key, "change": "changed", "fields": fields})
    for name, label in (("filter_version", "FILTER.md's version"), ("profile_sha256", "Jane's profile")):
        if _clean(bound["evidence"].get(name)) != _clean(rebuilt["evidence"].get(name)):
            found.append({"posting": None, "change": f"{label} changed", "from": bound["evidence"].get(name),
                          "to": rebuilt["evidence"].get(name)})
    return found


def check(proposal: dict, decision, fresh: dict, now: datetime) -> dict:
    """Section 4's predicate, steps 1 to 7, with the clock passed in. Step 8 (closing) happens in `use`."""
    reasons = proposal_problems(proposal) + decision_problems(decision, proposal)
    if reasons:
        return {"status": "refused", "why": "the records break APPROVAL.md", "reasons": reasons, "changes": []}
    if expired(decision, now):
        return {"status": "refused", "why": "the yes has expired (rule 4)",
                "reasons": [f"now {utc_text(_seconds(now))} is not before {decision['expires_at']}"], "changes": []}
    if fresh["unverified"]:
        return {"status": "not_yet", "why": "a board could not be verified now, so the check cannot pass",
                "reasons": [f"{u['board']}: {u['why']}" for u in fresh["unverified"]], "changes": []}
    rebuilt = rebuild_bound(proposal["bound"], fresh)
    changes = differences(proposal["bound"], rebuilt)
    if changes or fingerprint(rebuilt) != decision["fingerprint"]:
        return {"status": "refused", "why": "the proposal changed after the decision (rule 3)",
                "reasons": ["the fresh fingerprint does not match the decided one"], "changes": changes,
                "cancels": True}
    return {"status": "pass", "why": "every check in Section 4 holds", "reasons": [], "changes": []}


def _close(path: Path, record: dict, pause=None) -> None:
    """Create the decision's closed.json, or raise FileExistsError: checking and closing are one step (Section 4)."""
    if pause is not None:
        pause()
    _create_exclusive(path, record)


def use(folder: Path, now: datetime, *, fetch_boards=None, queue_root: Path = QUEUE, pause_before_close=None) -> dict:
    """Write the approved postings to the queue only if every check holds; otherwise record why not."""
    folder = Path(folder)
    proposal = read_json(folder / "proposal.json")
    decision_path = folder / "decision.json"
    if not decision_path.exists():
        return _record_attempt(folder, now, {"status": "refused", "why": "there is no decision to use",
                                             "reasons": [], "changes": []})
    decision = read_json(decision_path)
    if (folder / "closed.json").exists():  # the atomic create below is what decides; this only explains early
        closed = read_json(folder / "closed.json")
        return _record_attempt(folder, now, {"status": "refused", "why": f"the decision is already closed by "
                                             f"{closed.get('by')}", "reasons": [], "changes": []})
    pre = proposal_problems(proposal) + decision_problems(decision, proposal)  # before any request is sent
    if pre:
        return _record_attempt(folder, now, {"status": "refused", "why": "the records break APPROVAL.md",
                                             "reasons": pre, "changes": []})
    if expired(decision, now):
        return _record_attempt(folder, now, {"status": "refused", "why": "the yes has expired (rule 4)",
                                             "reasons": [f"now {utc_text(_seconds(now))} is not before "
                                                         f"{decision['expires_at']}"], "changes": []})
    fresh = (fetch_boards or fetch_fresh)(proposal["bound"]["scope"]["boards"], now)
    verdict = check(proposal, decision, fresh, now)
    verdict["fresh"] = {k: fresh.get(k) for k in ("run_dir", "sources", "unverified", "filter_version",
                                                  "profile_sha256")}
    if verdict["status"] != "pass":
        if verdict.get("cancels"):  # rule 3: the yes stops counting, even if the text changes back later
            try:
                _close(folder / "closed.json", {"by": "cancel", "decision_id": decision["decision_id"],
                                                "proposal_id": proposal["proposal_id"],
                                                "cancelled_at": utc_text(_seconds(now)),
                                                "changes": verdict["changes"], "fresh_run": fresh.get("run_dir")})
            except FileExistsError:
                pass  # already closed by a use or a revocation at the same moment; nothing is written either way
        return _record_attempt(folder, now, verdict)
    record = {"by": "use", "decision_id": decision["decision_id"], "proposal_id": proposal["proposal_id"],
              "used_at": utc_text(_seconds(now)), "fingerprint": decision["fingerprint"],
              "fresh_run": fresh.get("run_dir"), "fresh_sources": fresh.get("sources")}
    try:
        _close(folder / "closed.json", record, pause_before_close)
    except FileExistsError:
        return _record_attempt(folder, now, {"status": "refused", "why": "the decision was closed by another use "
                                             "or a revocation at the same moment", "reasons": [], "changes": []})
    approved_keys = {f"{o['system']}:{o['board']}:{o['id']}" for o in decision["outcomes"] if o["outcome"] == "approve"}
    approved = [p for p in proposal["bound"]["target"]["postings"] if posting_key(p) in approved_keys]
    if not approved:
        return {"status": "used", "queue_file": None, "approved": 0, "why": "no posting was approved; nothing written"}
    queue_file = write_queue(Path(queue_root), decision, proposal, approved, now)
    _create_exclusive(folder / "queue-written.json", {"decision_id": decision["decision_id"],
                                                      "queue_file": queue_file.name,
                                                      "written_at": utc_text(_seconds(now))})
    return {"status": "used", "queue_file": queue_file, "approved": len(approved), "why": "every check held"}


def _record_attempt(folder: Path, now: datetime, verdict: dict) -> dict:
    """A refused or not-yet use is a recorded outcome, never only an error message (Section 4)."""
    attempts = Path(folder) / "attempts"
    attempts.mkdir(exist_ok=True)
    stamp = evidence.run_id_for(_seconds(now))
    for n in range(1, 1000):
        try:
            _create_exclusive(attempts / f"{stamp}-{n}-{verdict['status']}.json",
                              {**verdict, "at": utc_text(_seconds(now))})
            break
        except FileExistsError:
            continue
    return verdict


def write_queue(queue_root: Path, decision: dict, proposal: dict, approved: list, now: datetime) -> Path:
    """Jane's apply queue: a new version holding the previous postings plus the newly approved ones."""
    queue_root.mkdir(parents=True, exist_ok=True)
    while True:
        versions = sorted(int(m.group(1)) for m in (_QUEUE_NAME.fullmatch(p.name) for p in queue_root.iterdir()) if m)
        previous = read_json(queue_root / f"queue.v{versions[-1]}.json") if versions else None
        keys = {posting_key(p) for p in previous["postings"]} if previous else set()
        number = (versions[-1] + 1) if versions else 1
        data = {"format": QUEUE_FORMAT, "version": number,
                "previous": f"queue.v{versions[-1]}.json" if versions else None,
                "written_at": utc_text(_seconds(now)), "decision_id": decision["decision_id"],
                "proposal_id": proposal["proposal_id"], "fingerprint": decision["fingerprint"],
                "added": [posting_key(p) for p in approved if posting_key(p) not in keys],
                "postings": (previous["postings"] if previous else []) +
                [p for p in approved if posting_key(p) not in keys]}
        path = queue_root / f"queue.v{number}.json"
        try:
            _create_exclusive(path, data)
            return path
        except FileExistsError:
            continue  # another decision wrote this version first; build on it


# ---------------------------------------------------------------- revocation (Section 5)

def revoke(folder: Path, *, reason: str, approver: str, now: datetime) -> dict:
    folder = Path(folder)
    proposal = load_proposal(folder)
    if not (folder / "decision.json").exists():
        raise Refused("refused: there is no decision to revoke")
    decision = read_json(folder / "decision.json")
    if approver != APPROVER:
        raise Refused(f"refused: only {APPROVER} may revoke (rule 2)")
    if not isinstance(reason, str) or not reason.strip():
        raise Refused("refused: a revocation needs a reason (rule 2)")
    record = {"by": "revoke", "decision_id": decision["decision_id"], "proposal_id": proposal["proposal_id"],
              "revoked_by": approver, "authority": AUTHORITY, "reason": reason.strip(),
              "revoked_at": utc_text(_seconds(now)),
              "started_work": "none: a revocation wins only if the decision has not been used"}
    try:
        _close(folder / "closed.json", record)
    except FileExistsError:
        closed = read_json(folder / "closed.json")
        raise Refused(f"refused: the decision is already closed by {closed.get('by')}"
                      + (f" at {closed.get('used_at')}; the queue version it wrote stays, remove it by hand if needed"
                         if closed.get("by") == "use" else "")) from None
    return record


# ---------------------------------------------------------------- the status report (Section 6)

def status_report(entries: list, now: datetime) -> dict:
    known = statuses(entries, now)
    counts = {k: 0 for k in OUTCOMES}
    minutes, invalid = [], []
    for entry in entries:
        decision = entry.get("decision")
        if not decision:
            continue
        if decision_problems(decision, entry["proposal"]):
            invalid.append(entry["proposal"].get("proposal_id"))
            continue
        for outcome in decision["outcomes"]:
            counts[outcome["outcome"]] += 1
        minutes.append(round((parse_utc(decision["decided_at"]) - parse_utc(decision["review_started_at"]))
                             .total_seconds() / 60, 1))
    by_status = {}
    for key, value in known.items():
        by_status.setdefault(value["status"], []).append(key)
    return {"proposals": len(entries), "budget": BUDGET, "budget_note": "an assumption until review time is measured",
            "review_minutes": minutes, "outcomes": counts, "postings_by_status": by_status,
            "held_escalations": [{"posting": k, "waits_for": v["escalated_to"]} for k, v in known.items()
                                 if v["status"] == "held"], "invalid_decisions": invalid}
