#!/usr/bin/env python3
"""Kaggle solutions knowledge base: validate, search, query, and index survey/kaggle_kb.

Design doc: docs/kaggle_kb.md
Related: tests/test_kaggle_kb.py (behavior tests), survey/kaggle_kb/taxonomy.json (allowed values),
    survey/kaggle_kb/SURVEY_BRIEF.md, VERIFY_BRIEF.md, and PATTERN_BRIEF.md (rules for the agents that write records),
    .claude/skills/kaggle-kb/SKILL.md (how agents search), .claude/rules/kaggle-kb.md (rules for editing)
Standard library only, so any agent can run it with plain python3 (3.9 or later).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sqlite3
import sys
import time
import unicodedata
import uuid
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from itertools import islice
from pathlib import Path
from typing import TextIO

DEFAULT_ROOT = Path(__file__).resolve().parent.parent / "survey" / "kaggle_kb"

Check = Callable[[object, str, dict, list], None]


def storable(value: str, path: str, errors: list) -> None:
    """Reject half of a surrogate pair. A JSON escape and a command-line argument that is not UTF-8 can hold one, but no
    UTF-8 file and no SQLite database can."""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        errors.append(f"{path}: cannot be stored as UTF-8: {exc}")


def text(min_len: int = 1) -> Check:
    def check(value, path, vocab, errors):
        if not isinstance(value, str) or len(value.strip()) < min_len:
            errors.append(f"{path}: expected text of at least {min_len} characters")
        else:
            storable(value, path, errors)

    return check


def url(value, path, vocab, errors):
    if not isinstance(value, str) or not re.fullmatch(r"https?://\S+", value):
        errors.append(f"{path}: expected an http(s) URL")
    else:
        storable(value, path, errors)


def digest(value, path, vocab, errors):
    if not isinstance(value, str) or not re.fullmatch(r"(v2:)?[0-9a-f]{64}", value):
        errors.append(f"{path}: expected a SHA-256 hex digest written by the seal command")


def anything(value, path, vocab, errors):
    """Accept any value. For list items that a later check judges one by one."""


def integer(low: int, high: int) -> Check:
    def check(value, path, vocab, errors):
        if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
            errors.append(f"{path}: expected an integer from {low} to {high}")

    return check


def enum(vocab_name: str) -> Check:
    def check(value, path, vocab, errors):
        if not isinstance(value, str) or value not in vocab[vocab_name]:
            errors.append(f"{path}: {value!r} is not in taxonomy.json {vocab_name}")

    return check


def listof(item: Check, min_items: int = 0) -> Check:
    def check(value, path, vocab, errors):
        if not isinstance(value, list) or len(value) < min_items:
            errors.append(f"{path}: expected a list of at least {min_items} items")
            return
        for i, element in enumerate(value):
            item(element, f"{path}[{i}]", vocab, errors)

    return check


def nullable(inner: Check) -> Check:
    def check(value, path, vocab, errors):
        if value is not None:
            inner(value, path, vocab, errors)

    return check


def vocabulary(value, path, vocab, errors):
    if not isinstance(value, dict) or not value or not all(isinstance(item, str) for item in value.values()):
        errors.append(f"{path}: expected an object that maps each allowed value to its description")
    else:
        for word in (*value, *value.values()):
            storable(word, path, errors)


def obj(required: dict[str, Check], optional: dict[str, Check] | None = None) -> Check:
    optional = optional or {}

    def check(value, path, vocab, errors):
        if not isinstance(value, dict):
            errors.append(f"{path}: expected an object")
            return
        prefix = f"{path}." if path else ""
        for key in required:
            if key not in value:
                errors.append(f"{prefix}{key}: missing")
        for key, element in value.items():
            spec = required.get(key, optional.get(key))
            if spec is None:
                printable = key.encode("utf-8", "backslashreplace").decode("utf-8")
                errors.append(f"{prefix}{printable}: unknown key")
            else:
                spec(element, f"{prefix}{key}", vocab, errors)

    return check


TAXONOMY = obj(
    {
        "schema_version": integer(1, 1),
        "kinds": vocabulary,
        "domains": vocabulary,
        "task_types": vocabulary,
        "traits": vocabulary,
        "categories": vocabulary,
        "gap_types": vocabulary,
        "contrast_basis": vocabulary,
        "evidence_levels": vocabulary,
        "evidence_level_order": listof(text(), 1),
        "confidence": vocabulary,
        "medals": vocabulary,
        "source_kinds": vocabulary,
        "access": vocabulary,
        "verdicts": vocabulary,
    }
)

SOURCE = obj({"url": url, "kind": enum("source_kinds"), "access": enum("access")}, {"note": text()})

SOLUTION = obj(
    {
        "id": text(),
        "rank": nullable(integer(1, 100_000)),
        "team": text(),
        "medal": enum("medals"),
        "sources": listof(SOURCE, 1),
        "summary": text(40),
        "key_points": listof(text(), 1),
    },
    {"what_didnt_work": listof(text()), "stack": listof(text()), "score": nullable(text())},
)

INSIGHT = obj(
    {
        "id": text(),
        "title": text(10),
        "category": enum("categories"),
        "gap_type": enum("gap_types"),
        "winners_did": text(20),
        "field_did": text(20),
        "contrast_basis": enum("contrast_basis"),
        "why_it_mattered": text(20),
        "impact": nullable(text()),
        "transfer": text(20),
        "ranks": listof(integer(1, 100_000)),
        "evidence": listof(obj({"url": url}, {"quote": text(), "note": text()}), 1),
        "evidence_level": enum("evidence_levels"),
        "confidence": enum("confidence"),
        "tags": listof(text()),
    }
)

COMPETITION = obj(
    {
        "schema_version": integer(1, 1),
        "slug": text(),
        "title": text(),
        "url": url,
        "year": integer(2009, 2100),
        "kind": enum("kinds"),
        "domains": listof(enum("domains"), 1),
        "task_types": listof(enum("task_types"), 1),
        "traits": listof(enum("traits")),
        "metric": text(),
        "n_teams": nullable(integer(1, 10_000_000)),
        "summary": text(40),
        "baseline": text(20),
        "what_separated_top": text(40),
        "sources": listof(SOURCE),
        "solutions": listof(SOLUTION, 1),
        "insights": listof(INSIGHT, 1),
        "survey": obj({"date": text(10), "model": text(), "sources_fetched": integer(0, 1000), "limitations": text()}),
    },
    {"leaderboard_note": text()},
)

PATTERN = obj(
    {
        "id": text(),
        "title": text(10),
        "statement": text(40),
        "applies_when": text(20),
        "how_to_apply": listof(text(), 1),
        "anti_pattern": text(20),
        "domains": listof(enum("domains")),
        "categories": listof(enum("categories"), 1),
        "supporting_insights": listof(text()),
        "evidence": listof(obj({"url": url, "note": text()})),
        "tags": listof(text()),
    }
)

CHECK = obj(
    {"insight_id": text(), "verdict": enum("verdicts"), "note": text()},
    {"url": url, "content_hash": digest},
)

# check_verification() applies CHECK to each check, so that a broken one does not take the others down with it.
VERIFICATION = obj(
    {"slug": text(), "date": text(10), "model": text(), "checks": listof(anything, 1)},
    {"corrections": listof(text())},
)

QUEUE_ROW = obj(
    {
        "number": integer(1, 100_000),
        "slug": text(),
        "title": text(),
        "year": nullable(integer(2009, 2100)),
        "kind": nullable(text()),
        "teams": nullable(integer(0, 10_000_000)),
        "solution_ranks": listof(text()),
    },
    {
        "desc": nullable(text(0)),
        "metric": nullable(text(0)),
        "prize": nullable(text(0)),
        "yml_offset": nullable(integer(0, 10**9)),
    },
)


BLOCKED_ROW = obj({"slug": text(), "date": text(10), "reason": text(10)})


# Pages that say where a team placed or what the task was, not what the team did.
NOT_WRITTEN_BY_A_TEAM = {"leaderboard", "index", "competition_page"}


def team_sources(rec: dict) -> list[dict]:
    return [source for solution in rec["solutions"] for source in solution["sources"]]


def pages_read_from(rec: dict, ranks: list[int]) -> set[str]:
    """The fetched pages that the teams at these ranks wrote, or that any team wrote when `ranks` is empty."""
    return {
        source["url"]
        for solution in rec["solutions"]
        if not ranks or solution["rank"] in ranks
        for source in solution["sources"]
        if source["access"] == "fetched" and source["kind"] not in NOT_WRITTEN_BY_A_TEAM
    }


def check_competition(rec: dict, stem: str, errors: list, warnings: list) -> None:
    slug = rec["slug"]
    if slug != stem:
        errors.append(f"slug: {slug!r} does not match the file name {stem!r}")
    sources = rec["sources"] + team_sources(rec)
    listed = {source["url"] for source in sources}
    fetched = {source["url"] for source in sources if source["access"] == "fetched"}
    if rec["survey"]["sources_fetched"] != len(fetched):
        errors.append(
            f"survey.sources_fetched: {rec['survey']['sources_fetched']}, but this record lists {len(fetched)} "
            "different URLs with access fetched"
        )
    for i, insight in enumerate(rec["insights"]):
        cited = [evidence["url"] for evidence in insight["evidence"]]
        errors.extend(
            f"insights[{i}].evidence[{j}].url: not listed in this record's sources"
            for j, cited_url in enumerate(cited)
            if cited_url not in listed
        )
        if insight["evidence_level"] == "primary" and pages_read_from(rec, insight["ranks"]).isdisjoint(cited):
            errors.append(
                f"insights[{i}].evidence_level: primary needs an evidence URL that solutions[].sources of a team in "
                "ranks (of any team when ranks is empty) lists with access fetched and a kind other than "
                f"{', '.join(sorted(NOT_WRITTEN_BY_A_TEAM))}"
            )
    check_ids(rec, errors)
    check_ranks(rec, errors, warnings)


def check_ids(rec: dict, errors: list) -> None:
    slug = rec["slug"]
    for i, solution in enumerate(rec["solutions"]):
        name = f"r{solution['rank']}" if solution["rank"] else r"u[1-9]\d*"
        if not re.fullmatch(f"{re.escape(slug)}/{name}", solution["id"]):
            errors.append(
                f"solutions[{i}].id: {solution['id']!r} does not fit solutions[{i}].rank {solution['rank']}. "
                f"Use {slug}/r<rank>, or {slug}/u<number> when the rank is null"
            )
    for i, insight in enumerate(rec["insights"]):
        if not re.fullmatch(rf"{re.escape(slug)}/i[1-9]\d*", insight["id"]):
            errors.append(f"insights[{i}].id: {insight['id']!r} is not of the form {slug}/i<number>")
    for group in ("solutions", "insights"):
        seen = set()
        for i, item in enumerate(rec[group]):
            if item["id"] in seen:
                errors.append(f"{group}[{i}].id: duplicate id {item['id']!r}")
            seen.add(item["id"])


def check_ranks(rec: dict, errors: list, warnings: list) -> None:
    recorded = [solution["rank"] for solution in rec["solutions"]]
    errors.extend(
        f"solutions[{i}].rank: {rank} is above n_teams {rec['n_teams']}"
        for i, rank in enumerate(recorded)
        if rank and rec["n_teams"] and rank > rec["n_teams"]
    )
    for i, insight in enumerate(rec["insights"]):
        ranks = insight["ranks"]
        errors.extend(
            f"insights[{i}].ranks: {rank} is not the rank of a solution in this record"
            for rank in ranks
            if rank not in recorded
        )
        if insight["contrast_basis"] == "lower_rank_writeup" and ranks:
            if not any(rank and rank > min(ranks) and rank not in ranks for rank in recorded):
                warnings.append(
                    f"insights[{i}].contrast_basis: lower_rank_writeup, but no solution outside ranks is known to rank "
                    f"below {min(ranks)}. Add the lower-ranked write-up to solutions or name another basis. It may "
                    "stay when a higher-ranked team names the idea as its own miss"
                )


def fingerprint(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode("utf-8")).hexdigest()


def content_hash(rec: dict, insight: dict) -> str:
    """Fingerprint what an insight says and which teams its ranks point to.

    Key order, the order of the solutions, and file formatting do not change it.
    """
    teams = [
        {key: solution[key] for key in ("id", "rank", "team")}
        for solution in rec["solutions"]
        if solution["rank"] in insight["ranks"]
    ]
    return "v2:" + fingerprint({"insight": insight, "teams": sorted(teams, key=lambda team: team["rank"])})


def first_form_hash(insight: dict) -> str:
    """What content_hash was before it covered the teams. seal replaces it when it still matches the insight."""
    return fingerprint(insight)


def cited_pages(rec: dict, insight: dict) -> set[str]:
    """The addresses of the pages an insight cites, including the old thread address of a Kaggle write-up.

    A write-up still answers at /c/<slug>/discussion/<id>. Surveyors who came in that way note the full address in the
    source. A thread of another competition, or a number without its competition, does not count.
    """
    pages = {evidence["url"] for evidence in insight["evidence"]}
    address = rf"https?://(?:www\.)?kaggle\.com/(?:c|competitions)/{re.escape(rec['slug'])}/(discussion/\d+)"
    threads = {
        thread
        for source in team_sources(rec) + rec["sources"]
        if source["url"] in pages and "/writeups/" in source["url"]
        for thread in re.findall(address, source.get("note", ""))
    }
    return pages | {
        f"https://www.kaggle.com/{prefix}/{rec['slug']}/{thread}"
        for prefix in ("c", "competitions")
        for thread in threads
    }


def check_verification(rec: dict, stem: str, kb: Kb, errors: list, warnings: list) -> list[dict]:
    """Report what is wrong with a verification file. Return its valid checks, whatever is wrong with the others."""
    slug = rec["slug"]
    if slug != stem:
        errors.append(f"slug: {slug!r} does not match the file name {stem!r}")
        return []
    checks_of = Counter(str(check.get("insight_id")) for check in rec["checks"] if isinstance(check, dict))
    valid = []
    for i, check in enumerate(rec["checks"]):
        problems: list[str] = []
        CHECK(check, f"checks[{i}]", kb.vocab, problems)
        if not problems:
            check_one(kb.competitions.get(slug), check, f"checks[{i}]", problems, warnings)
            if checks_of[check["insight_id"]] > 1:
                problems.append(f"checks[{i}].insight_id: duplicate check of {check['insight_id']!r}")
        if problems:
            errors.extend(problems)
        else:
            valid.append(check)
    return valid


def check_one(record: dict | None, check: dict, where: str, errors: list, warnings: list) -> None:
    insight_id = check["insight_id"]
    insight = next((i for i in record["insights"] if i["id"] == insight_id), None) if record else None
    seal = "Run: python3 tools/kaggle_kb.py seal <this file>"
    if insight is None:
        errors.append(f"{where}.insight_id: {insight_id!r} is not an insight of a valid record of this competition")
    elif "content_hash" not in check:
        errors.append(f"{where}.content_hash: missing. {seal}")
    elif not check["content_hash"].startswith("v2:"):
        errors.append(f"{where}.content_hash: written before the hash covered the teams in ranks. {seal}")
    if check["verdict"] != "unverifiable":
        if "url" not in check:
            errors.append(f"{where}.url: missing. {check['verdict']} needs the page it rests on ({insight_id})")
        elif insight and check.get("content_hash") == content_hash(record, insight):
            check_page(record, insight, check, f"{where}.url", errors, warnings)


def check_page(record: dict, insight: dict, check: dict, where: str, errors: list, warnings: list) -> None:
    """Require a verdict to rest on a page that the insight cites.

    `supported` makes an insight pass --verified and `unsupported` bars it from patterns, so both must. `partial`
    changes no result, so a page that only the record lists is a warning there. A stale check never gets here.
    """
    page = check["url"]
    if page in cited_pages(record, insight):
        return
    listed = {source["url"] for source in record["sources"] + team_sources(record)}
    problem = f"{where}: {page} is not an evidence URL of {insight['id']}. "
    if check["verdict"] == "partial" and page in listed:
        warnings.append(
            problem + "Name a page that the insight cites, or cite this one in the insight and check it again"
        )
    else:
        errors.append(
            problem + "Write the evidence URL the verdict rests on as the insight gives it, without a proxy prefix"
        )


# The insight fields that VERIFY_BRIEF.md tells a verifier to judge. Printed wherever a verdict is.
VERDICT_COVERS = ("winners_did", "impact", "ranks")
# The record fields that state what teams did and that no verifier judges. Marked as such wherever they are printed.
OUTSIDE_VERDICTS = ("baseline", "what_separated_top", "leaderboard_note", "solutions")


def current_verification(verification: dict, check: dict, record: dict, insight: dict) -> dict:
    """Join a sealed check to its insight. The verdict is `stale` once the insight or a team in its ranks changed."""
    return {
        "verdict": check["verdict"] if check["content_hash"] == content_hash(record, insight) else "stale",
        "verdict_when_checked": check["verdict"],
        "covers": list(VERDICT_COVERS),
        "date": verification["date"],
        "model": verification["model"],
        "url": check.get("url"),
        "note": check["note"],
    }


@dataclass
class Kb:
    """In-memory view of survey/kaggle_kb, holding only records that passed validation.

    Design doc: docs/kaggle_kb.md
    Built by load(). Read by the Doc builders (insight_docs, solution_docs, pattern_docs), by build_database(),
    and by the report commands. `errors` keeps what load() rejected, as (file, message).
    `warnings` keeps what validate prints about valid files.
    `verifications` maps an insight id to current_verification(), whose `verdict` is the one to trust. It also holds
    the valid checks of a file whose other checks are broken. `verified_slugs` and `files` leave such a file out.
    `recorded` names each competition that has a record file, valid or not. `missing` maps a file that load() looked for
    in vain to what that means. Other agents write records meanwhile, so no command looks at the folder a second time.
    """

    root: Path
    vocab: dict
    competitions: dict[str, dict] = field(default_factory=dict)
    patterns: dict[str, dict] = field(default_factory=dict)
    verifications: dict[str, dict] = field(default_factory=dict)
    verified_slugs: set = field(default_factory=set)
    queue: list[dict] = field(default_factory=list)
    blocked: dict[str, dict] = field(default_factory=dict)
    files: list[Path] = field(default_factory=list)
    loaded: set = field(default_factory=set)
    recorded: set[str] = field(default_factory=set)
    missing: dict[Path, str] = field(default_factory=dict)
    errors: list[tuple[Path, str]] = field(default_factory=list)
    warnings: list[tuple[Path, str]] = field(default_factory=list)

    def insights(self) -> dict[str, dict]:
        return {insight["id"]: insight for rec in self.competitions.values() for insight in rec["insights"]}

    def verdict(self, insight_id: str) -> str | None:
        return self.verifications.get(insight_id, {}).get("verdict")

    def invalid_files(self, subdir: str = "") -> list[Path]:
        return sorted({path for path, _ in self.errors if (self.root / subdir) in path.parents})


def read_record(path: Path, schema: Check, vocab: dict) -> tuple[dict, list[str]]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {}, [f"not readable as JSON: {exc}"]
    errors: list[str] = []
    schema(value, "", vocab, errors)
    return value, errors


def read_json_files(kb: Kb, subdir: str, schema: Check) -> Iterable[tuple[Path, dict, list[str]]]:
    for path in sorted((kb.root / subdir).glob("*.json")):
        kb.loaded.add(path.resolve())
        value, errors = read_record(path, schema, kb.vocab)
        yield path, value, errors


def read_taxonomy(root: Path) -> tuple[dict, list[str]]:
    vocab, errors = read_record(root / "taxonomy.json", TAXONOMY, {})
    if not errors and sorted(vocab["evidence_level_order"]) != sorted(vocab["evidence_levels"]):
        errors.append("evidence_level_order: must list each key of evidence_levels once, strongest first")
    return vocab, errors


def load(root: Path, vocab: dict) -> Kb:
    kb = Kb(root=root, vocab=vocab)

    for path, rec, errors in read_json_files(kb, "competitions", COMPETITION):
        kb.recorded.add(path.stem)
        warnings: list[str] = []
        if not errors:
            check_competition(rec, path.stem, errors, warnings)
        if errors:
            kb.errors.extend((path, message) for message in errors)
        else:
            kb.warnings.extend((path, message) for message in warnings)
            kb.competitions[rec["slug"]] = rec
            kb.files.append(path)

    insights = kb.insights()

    for path, verification, errors in read_json_files(kb, "verification", VERIFICATION):
        warnings = []
        checks = [] if errors else check_verification(verification, path.stem, kb, errors, warnings)
        for check in checks:
            insight_id = check["insight_id"]
            kb.verifications[insight_id] = current_verification(
                verification, check, kb.competitions[path.stem], insights[insight_id]
            )
        if errors:
            kb.errors.extend((path, message) for message in errors)
        else:
            kb.warnings.extend((path, message) for message in warnings)
            kb.files.append(path)
            kb.verified_slugs.add(verification["slug"])

    for path, pattern, errors in read_json_files(kb, "patterns", PATTERN):
        if not errors:
            check_pattern(pattern, path.stem, kb, errors)
        if errors:
            kb.errors.extend((path, message) for message in errors)
        else:
            kb.patterns[pattern["id"]] = pattern
            kb.files.append(path)

    queue_index = root / "queue" / "index.jsonl"
    queue = read_jsonl(kb, queue_index, QUEUE_ROW)
    if queue is None:  # no command may show that as an empty queue
        kb.missing[queue_index] = "missing, so there is no survey queue. Restore it from git"
        kb.warnings.extend(kb.missing.items())
    kb.queue = queue or []
    kb.blocked = {row["slug"]: row for row in read_jsonl(kb, root / "queue" / "blocked.jsonl", BLOCKED_ROW) or []}
    return kb


def check_pattern(pattern: dict, stem: str, kb: Kb, errors: list) -> None:
    """Judge a pattern by what the verifier found. Editing an insight afterwards does not make it supported."""
    if pattern["id"] != stem:
        errors.append(f"id: {pattern['id']!r} does not match the file name {stem!r}")
    if not pattern["evidence"] and len(supporting_competitions(pattern)) < 2:
        errors.append(
            "supporting_insights: a pattern without an evidence entry needs insights from at least two competitions"
        )
    insights = kb.insights()
    unreadable = {path.stem: path for path in kb.invalid_files("verification")}
    for insight_id in pattern["supporting_insights"]:
        verification = kb.verifications.get(insight_id)
        if insight_id not in insights:
            errors.append(f"supporting_insights: {insight_id!r} is not an insight in this knowledge base")
        elif verification and verification["verdict_when_checked"] == "unsupported":
            errors.append(
                f"supporting_insights: the verifier found {insight_id!r} unsupported by its source. "
                "Only a new check of the insight changes that"
            )
        elif not verification and insight_id.split("/")[0] in unreadable:
            errors.append(
                f"supporting_insights: the verdict on {insight_id!r} cannot be read until "
                f"{unreadable[insight_id.split('/')[0]]} is valid"
            )


def warn_of_missing_files(kb: Kb) -> bool:
    for path, problem in kb.missing.items():
        print(f"{path} is {problem}", file=sys.stderr)
    return bool(kb.missing)


def supporting_competitions(pattern: dict) -> set[str]:
    return {insight_id.split("/")[0] for insight_id in pattern["supporting_insights"]}


def read_jsonl(kb: Kb, path: Path, schema: Check) -> list[dict] | None:
    """Return the valid rows of a file, or None when there is no such file."""
    try:
        lines = path.read_bytes().splitlines()
    except FileNotFoundError:
        return None
    except OSError as exc:
        kb.errors.append((path, f"not readable: {exc}"))
        lines = []
    kb.loaded.add(path.resolve())
    rows = []
    first_line: dict[str, int] = {}
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line.decode("utf-8"))
        except ValueError as exc:  # not UTF-8, or not JSON
            kb.errors.append((path, f"line {line_number}: not valid JSON: {exc}"))
            continue
        errors: list[str] = []
        schema(row, f"line {line_number}", kb.vocab, errors)
        if not errors and first_line.setdefault(row["slug"], line_number) != line_number:
            errors.append(f"line {line_number}: {row['slug']!r} is already on line {first_line[row['slug']]}")
        if errors:
            kb.errors.extend((path, message) for message in errors)
        else:
            rows.append(row)
    return rows


def drop_ending(word: str) -> str:
    if word.endswith(("ies", "ied")) and len(word) > 5:
        return word[:-3] + "y"
    for suffix in ("ing", "ed", "s", "e"):
        if word.endswith(suffix) and not word.endswith("ss") and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            doubled = suffix in ("ing", "ed") and len(word) > 3 and word[-1] == word[-2] and word[-1] not in "aeioulsz"
            return word[:-1] if doubled else word
    return word[:-1] if word.endswith("ll") and len(word) > 5 else word


def stem(word: str) -> str:
    """Fold the inflected forms of a word to one token by dropping endings until none is left.

    One pass is not enough: it leaves embeddings, embedding, and embed as three tokens.
    """
    while (shorter := drop_ending(word)) != word:
        word = shorter
    return word


def tokenize(value: str) -> list[str]:
    return [stem(word) for word in re.findall(r"[a-z0-9]+", value.lower())]


def bag(*weighted: tuple[int, object]) -> Counter:
    counts: Counter = Counter()
    for weight, value in weighted:
        joined = " ".join(value) if isinstance(value, list) else (value or "")
        for token in tokenize(joined):
            counts[token] += weight
    return counts


@dataclass(frozen=True)
class Doc:
    """One searchable unit: an insight, a solution, or a pattern.

    Design doc: docs/kaggle_kb.md
    `facets` holds what the search filters test. A facet a Doc lacks never matches a
    filter on it, except `domain` set to None, which means the Doc applies to every domain.
    `row` is what `search --json` prints. Built from a Kb by the SCOPES builders, ranked by rank().
    """

    id: str
    tokens: Counter
    facets: dict
    row: dict


def competition_context(rec: dict) -> dict:
    return {
        "competition": rec["slug"],
        "competition_title": rec["title"],
        "year": rec["year"],
        "domains": rec["domains"],
        "task_types": rec["task_types"],
    }


def competition_facets(rec: dict) -> dict:
    return {
        "domain": set(rec["domains"]),
        "task": set(rec["task_types"]),
        "trait": set(rec["traits"]),
        "year": rec["year"],
        "slug": rec["slug"],
    }


def competition_bag(rec: dict) -> tuple:
    return (1, rec["title"]), (1, rec["domains"]), (1, rec["task_types"]), (1, rec["metric"])


def by_recency(kb: Kb) -> list[dict]:
    return sorted(kb.competitions.values(), key=lambda rec: (-rec["year"], rec["slug"]))


def insight_row(kb: Kb, rec: dict, insight: dict) -> dict:
    return {
        **competition_context(rec),
        **insight,
        "verdict": kb.verdict(insight["id"]),
        "verification": kb.verifications.get(insight["id"]),
    }


def insight_docs(kb: Kb) -> Iterable[Doc]:
    for rec in by_recency(kb):
        for insight in rec["insights"]:
            yield Doc(
                id=insight["id"],
                tokens=bag(
                    (3, insight["title"]),
                    (3, insight["tags"]),
                    (2, insight["category"]),
                    (2, insight["winners_did"]),
                    (1, insight["field_did"]),
                    (1, insight["why_it_mattered"]),
                    (1, insight["transfer"]),
                    (1, insight["impact"]),
                    *competition_bag(rec),
                ),
                facets={
                    **competition_facets(rec),
                    "category": {insight["category"]},
                    "gap": {insight["gap_type"]},
                    "evidence": insight["evidence_level"],
                    "verified": kb.verdict(insight["id"]) == "supported",
                },
                row=insight_row(kb, rec, insight),
            )


def solution_docs(kb: Kb) -> Iterable[Doc]:
    for rec in by_recency(kb):
        for solution in rec["solutions"]:
            yield Doc(
                id=solution["id"],
                tokens=bag(
                    (3, solution.get("stack", [])),
                    (2, solution["key_points"]),
                    (2, solution["summary"]),
                    (1, solution.get("what_didnt_work", [])),
                    (1, solution["team"]),
                    *competition_bag(rec),
                ),
                facets=competition_facets(rec),
                row={**competition_context(rec), **solution},
            )


def pattern_docs(kb: Kb) -> Iterable[Doc]:
    for pattern in sorted(kb.patterns.values(), key=lambda p: p["id"]):
        yield Doc(
            id=pattern["id"],
            tokens=bag(
                (3, pattern["title"]),
                (3, pattern["tags"]),
                (2, pattern["statement"]),
                (2, pattern["categories"]),
                (1, pattern["applies_when"]),
                (1, pattern["how_to_apply"]),
                (1, pattern["anti_pattern"]),
                (1, pattern["domains"]),
            ),
            facets={"domain": set(pattern["domains"]) or None, "category": set(pattern["categories"])},
            row={**pattern, "n_supporting_competitions": len(supporting_competitions(pattern))},
        )


def passes(doc: Doc, args: argparse.Namespace, evidence_order: list[str]) -> bool:
    """Apply the search filters. main() has already rejected filters the scope does not list in SCOPE_FILTERS."""
    facets = doc.facets

    def any_of(name: str) -> bool:
        wanted = getattr(args, name)
        return not wanted or facets[name] is None or bool(facets[name] & set(wanted))

    if not all(any_of(name) for name in ("domain", "task", "trait", "category", "gap")):
        return False
    if args.year_from and facets["year"] < args.year_from:
        return False
    if args.slug and facets["slug"] != args.slug:
        return False
    if args.verified and not facets["verified"]:
        return False
    if args.min_evidence and evidence_order.index(facets["evidence"]) > evidence_order.index(args.min_evidence):
        return False
    return True


BM25_K1, BM25_B = 1.5, 0.75


def rank(docs: list[Doc], query: str) -> list[Doc]:
    """Order docs by BM25 score. Docs with equal scores, and all docs without a query, keep the order given.

    The Doc builders give insights and solutions newest competition first, then by slug and record order,
    and patterns by id. math.fsum keeps equal scores equal whatever order the terms are added in.
    """
    terms = set(tokenize(query))
    if not terms or not docs:
        return docs
    average = sum(sum(doc.tokens.values()) for doc in docs) / len(docs) or 1
    doc_freq = Counter(term for doc in docs for term in terms if term in doc.tokens)

    def score(doc: Doc) -> float:
        damping = BM25_K1 * (1 - BM25_B + BM25_B * sum(doc.tokens.values()) / average)
        return math.fsum(
            math.log(1 + (len(docs) - doc_freq[term] + 0.5) / (doc_freq[term] + 0.5))
            * doc.tokens[term]
            * (BM25_K1 + 1)
            / (doc.tokens[term] + damping)
            for term in terms
            if term in doc.tokens
        )

    scored = [(score(doc), doc) for doc in docs]
    return [doc for value, doc in sorted(scored, key=lambda pair: -pair[0]) if value > 0]


def context_line(row: dict) -> str:
    return f"{row['competition_title']} ({row['year']}; {', '.join(row['domains'])}; {', '.join(row['task_types'])})"


def verdict_label(row: dict) -> str:
    verification = row["verification"]
    if verification is None:
        return " · verifier: not checked"
    if row["verdict"] == "stale":
        return f" · verifier: stale, was {verification['verdict_when_checked']} before the insight or team was edited"
    return f" · verifier: {row['verdict']} on {', '.join(verification['covers'])}"


def trust_label(row: dict) -> str:
    return f"{row['evidence_level']}/{row['confidence']}{verdict_label(row)}"


def render_insight(row: dict) -> str:
    lines = [
        f"{row['id']}  [{row['category']} · {row['gap_type']} · {trust_label(row)}]  {context_line(row)}",
        f"  {row['title']}",
        f"  winners:  {row['winners_did']}",
        f"  field:    {row['field_did']} (basis: {row['contrast_basis']})",
        f"  why:      {row['why_it_mattered']}",
    ]
    if row["impact"]:
        lines.append(f"  impact:   {row['impact']}")
    lines.append(f"  transfer: {row['transfer']}")
    if row["ranks"]:
        lines.append(f"  ranks:    {', '.join(map(str, row['ranks']))}")
    return "\n".join(lines)


def render_insight_with_evidence(row: dict) -> str:
    lines = [render_insight(row)]
    for evidence in row["evidence"]:
        lines.append(f"  evidence: {evidence['url']}")
        if evidence.get("quote"):
            lines.append(f'    quote:  "{evidence["quote"]}"')
        if evidence.get("note"):
            lines.append(f"    note:   {evidence['note']}")
    verification = row["verification"]
    if verification:
        page = f", on {verification['url']}" if verification["url"] else ""
        lines.append(f"  verifier: {verification['note']} ({verification['model']}, {verification['date']}{page})")
    return "\n".join(lines)


def render_solution(row: dict) -> str:
    rank_label = f"rank {row['rank']}" if row["rank"] else "rank unknown"
    lines = [
        f"{row['id']}  [{rank_label} · {row['medal']} · no verdict covers this]  {row['team']}, {context_line(row)}",
        f"  {row['summary']}",
    ]
    lines.extend(f"  + {point}" for point in row["key_points"])
    lines.extend(f"  - did not work: {point}" for point in row.get("what_didnt_work", []))
    if row.get("stack"):
        lines.append(f"  stack: {', '.join(row['stack'])}")
    lines.extend(f"  source: {source['url']} ({source['access']})" for source in row["sources"])
    return "\n".join(lines)


def render_pattern(row: dict) -> str:
    categories = ", ".join(row["categories"])
    domains = ", ".join(row["domains"]) or "all domains"
    lines = [
        f"{row['id']}  [pattern · {categories} · {row['n_supporting_competitions']} competitions · {domains}]",
        f"  {row['title']}",
        f"  {row['statement']}",
        f"  when:         {row['applies_when']}",
    ]
    lines.extend(f"  how {i}:        {step}" for i, step in enumerate(row["how_to_apply"], 1))
    lines.append(f"  anti-pattern: {row['anti_pattern']}")
    if row["supporting_insights"]:
        lines.append(f"  support:      {', '.join(row['supporting_insights'])}")
    lines.extend(f"  source:       {evidence['url']}" for evidence in row["evidence"])
    return "\n".join(lines)


SCOPES: dict[str, tuple[Callable[[Kb], Iterable[Doc]], Callable[[dict], str]]] = {
    "insights": (insight_docs, render_insight),
    "solutions": (solution_docs, render_solution),
    "patterns": (pattern_docs, render_pattern),
}

COMPETITION_FILTERS = {"domain", "task", "trait", "year_from", "slug"}
SCOPE_FILTERS = {
    "insights": COMPETITION_FILTERS | {"category", "gap", "min_evidence", "verified"},
    "solutions": COMPETITION_FILTERS,
    "patterns": {"domain", "category"},
}


def render_brief(row: dict) -> str:
    if "category" in row:
        label = f"[{row['category']} · {trust_label(row)}]  "
    else:
        label = f"[{', '.join(row['categories'])}]  " if "categories" in row else ""
    return f"{row['id']}  {label}{row.get('title') or row.get('team')}"


def emit(rows: list[dict], as_json: bool, render: Callable[[dict], str]) -> None:
    if as_json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    else:
        print("\n\n".join(render(row) for row in rows) if rows else "no results")


def cmd_validate(kb: Kb, args: argparse.Namespace) -> int:
    wanted = {Path(p).resolve() for p in args.paths}
    errors = [(path, message) for path, message in kb.errors if not wanted or path.resolve() in wanted]
    errors += [
        (path, "file does not exist" if not path.exists() else f"not a record file under {kb.root}")
        for path in sorted(wanted - kb.loaded)
    ]
    for path, message in errors:
        print(f"{path}: {message}")
    if errors:
        print(f"FAILED: {len(errors)} problems")
        return 1
    print(
        f"OK: {len(kb.competitions)} competitions, {len(kb.insights())} insights, {len(kb.patterns)} patterns, "
        f"{len(kb.verified_slugs)} verified competitions, {len(kb.queue)} queue rows"
    )
    for insight_id, verification in kb.verifications.items():
        name = insight_id.split("/")[0] + ".json"
        files = {(kb.root / subdir / name).resolve() for subdir in ("competitions", "verification")}
        if verification["verdict"] == "stale" and (not wanted or files & wanted):
            print(
                f"stale verdict: {insight_id} or a team in its ranks was edited after it was verified. "
                "Check it against its source again."
            )
    for path, message in kb.warnings:
        if not wanted or path.resolve() in wanted:
            print(f"warning: {path}: {message}")
    return 0


def cmd_seal(kb: Kb, args: argparse.Namespace) -> int:
    insights = kb.insights()
    failed = False
    for path in args.paths:
        if path.resolve().parent != (kb.root / "verification").resolve():
            verification, errors = {}, [f"not a verification file under {kb.root / 'verification'}"]
        else:
            verification, errors = read_record(path, VERIFICATION, kb.vocab)
        if not errors:
            listof(CHECK)(verification["checks"], "checks", kb.vocab, errors)
        if not errors:
            for i, check in enumerate(verification["checks"]):
                insight = insights.get(check["insight_id"])
                if insight is None:
                    continue
                current = content_hash(kb.competitions[insight["id"].split("/")[0]], insight)
                if check.get("content_hash") in (None, first_form_hash(insight)):
                    check["content_hash"] = current
                elif check["content_hash"] != current:
                    errors.append(
                        f"checks[{i}].content_hash: {insight['id']!r} or a team in its ranks was edited after it was "
                        "verified. Check it against its source again, write the new verdict without content_hash, "
                        "and seal"
                    )
        if not errors:
            check_verification(verification, path.stem, kb, errors, [])
        if errors:
            failed = True
            print("\n".join(f"{path}: {message}" for message in errors))
        else:
            path.write_text(json.dumps(verification, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"sealed {path}: {len(verification['checks'])} checks")
    return 1 if failed else 0


def cmd_search(kb: Kb, args: argparse.Namespace) -> int:
    build, render = SCOPES[args.scope]
    docs = [doc for doc in build(kb) if passes(doc, args, kb.vocab["evidence_level_order"])]
    rows = [doc.row for doc in rank(docs, args.query or "")[: args.limit]]
    if args.brief and not args.json:
        print("\n".join(render_brief(row) for row in rows) or "no results")
    else:
        emit(rows, args.json, render)
    return 0


def cmd_similar(kb: Kb, args: argparse.Namespace) -> int:
    metric_terms = set(tokenize(args.metric or ""))
    rows = []
    for rec in by_recency(kb):
        score = float(
            3 * len(set(args.domain) & set(rec["domains"]))
            + 2 * len(set(args.task) & set(rec["task_types"]))
            + len(set(args.trait) & set(rec["traits"]))
        )
        if metric_terms:
            own = set(tokenize(rec["metric"]))
            score += 2 * len(metric_terms & own) / len(metric_terms | own)
        if score > 0:
            rows.append(
                {
                    "slug": rec["slug"],
                    "title": rec["title"],
                    "year": rec["year"],
                    "score": round(score, 2),
                    "domains": rec["domains"],
                    "task_types": rec["task_types"],
                    "traits": rec["traits"],
                    "metric": rec["metric"],
                    "what_separated_top": rec["what_separated_top"],
                    "outside_verdicts": ["what_separated_top"],
                    "insights": [
                        {
                            **{key: i[key] for key in ("id", "category", "title", "evidence_level", "confidence")},
                            "verdict": kb.verdict(i["id"]),
                            "covers": kb.verifications.get(i["id"], {}).get("covers"),
                        }
                        for i in rec["insights"]
                    ],
                }
            )
    rows.sort(key=lambda row: -row["score"])

    def render(row: dict) -> str:
        lines = [
            f"{row['slug']}  [score {row['score']}]  {row['title']} ({row['year']}; {', '.join(row['domains'])}; "
            f"{', '.join(row['task_types'])}; metric: {row['metric']})",
            f"  traits: {', '.join(row['traits'])}",
            f"  what separated the top (surveyor's summary, no verdict covers it): {row['what_separated_top']}",
        ]
        for i in row["insights"]:
            label = trust_label({**i, "verification": kb.verifications.get(i["id"])})
            lines.append(f"  {i['id']}  [{i['category']} · {label}] {i['title']}")
        return "\n".join(lines)

    emit(rows[: args.limit], args.json, render)
    return 0


def render_competition(row: dict) -> str:
    header = [
        f"# {row['title']} ({row['slug']}, {row['year']}, {row['kind']})",
        f"url: {row['url']}",
        f"domains: {', '.join(row['domains'])} | tasks: {', '.join(row['task_types'])} | metric: {row['metric']}"
        f" | teams: {row['n_teams']}",
        f"traits: {', '.join(row['traits'])}",
        f"summary: {row['summary']}",
        f"note: verdicts are about insights, so no verdict covers {', '.join(OUTSIDE_VERDICTS)}. They are the "
        "surveyor's own summary and can repeat a claim that a verdict corrected",
        f"baseline: {row['baseline']}",
        f"what separated the top: {row['what_separated_top']}",
    ]
    if row.get("leaderboard_note"):
        header.append(f"leaderboard: {row['leaderboard_note']}")
    header.append(
        f"survey: {row['survey']['date']} by {row['survey']['model']}, {row['survey']['sources_fetched']} sources"
        f" fetched. Limitations: {row['survey']['limitations']}"
    )
    blocks = ["\n".join(header), "## Solutions"]
    blocks.extend(render_solution({**competition_context(row), **solution}) for solution in row["solutions"])
    blocks.append("## Insights")
    blocks.extend(render_insight_with_evidence(insight) for insight in row["insights"])
    return "\n\n".join(blocks)


def find(kb: Kb, target: str) -> tuple[dict, Callable[[dict], str]] | None:
    """Look up any id. Returns what `show --json` prints and the function that renders it as text."""
    rec = kb.competitions.get(target)
    if rec:
        rows = [insight_row(kb, rec, insight) for insight in rec["insights"]]
        return {"outside_verdicts": list(OUTSIDE_VERDICTS), **rec, "insights": rows}, render_competition
    for scope, (build, render) in SCOPES.items():
        for doc in build(kb):
            if doc.id == target:
                return doc.row, render_insight_with_evidence if scope == "insights" else render
    return None


def cmd_show(kb: Kb, args: argparse.Namespace) -> int:
    found = find(kb, args.id)
    if found is None:
        print(f"{args.id}: no competition, solution, insight, or pattern has this id", file=sys.stderr)
        return 1
    row, render = found
    print(json.dumps(row, indent=2, ensure_ascii=False) if args.json else render(row))
    return 0


KIND_PRIORITY = {"featured": 4, "research": 4, "playground": -4, "getting started": -4, "analytics": -6}


def priority(row: dict) -> tuple[bool, float]:
    """Order the survey queue: competitions with many write-ups across ranks come first."""
    ranks = [int(r) for r in row["solution_ranks"] if r.isdigit()]
    score = float(min(len(ranks), 12))
    score += 4 if any(r <= 3 for r in ranks) else 0
    score += 3 if any(r > 20 for r in ranks) else 0
    score += KIND_PRIORITY.get((row["kind"] or "").lower(), 0)
    score += min(math.log10(max(row["teams"] or 1, 1)), 4)
    score += 0.3 * max((row["year"] or 2010) - 2015, 0)
    return bool(ranks), score


def cmd_queue(kb: Kb, args: argparse.Namespace) -> int:
    """List the competitions to survey next. With a row missing from either queue file, no such list can be trusted."""
    missing = warn_of_missing_files(kb)
    in_queue = {path: problem for path, problem in skipped_files(kb).items() if path.parent == kb.root / "queue"}
    if report_skipped_files(in_queue, sys.stderr) or missing:
        return 1
    for path in kb.invalid_files("competitions"):
        print(f"not offered, because its record exists but is invalid: {path}", file=sys.stderr)
    skip = kb.recorded | set(kb.blocked) | set(args.exclude)
    ranked = sorted(((priority(row), row) for row in kb.queue if row["slug"] not in skip), key=lambda p: p[0])
    taken: Counter = Counter()
    rows = []
    for (_, score), row in reversed(ranked):
        if args.per_year and taken[row["year"]] >= args.per_year:
            continue
        taken[row["year"]] += 1
        rows.append({**row, "priority": round(score, 1)})
    rows = rows[: args.limit]
    emit(
        rows,
        args.json,
        lambda row: (
            f"{row['slug']}  [{row['priority']}]  {row['title']} ({row['year']}; {row['kind']}; "
            f"{row['teams']} teams; write-up ranks: {', '.join(row['solution_ranks']) or 'none'})"
        ),
    )
    return 0


def cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def index_markdown(kb: Kb) -> str:
    lines = [
        "# Kaggle solutions knowledge base index",
        "",
        "Generated by `python3 tools/kaggle_kb.py index`. Do not edit by hand.",
        "",
        f"{len(kb.competitions)} competitions, "
        f"{sum(len(rec['solutions']) for rec in kb.competitions.values())} solutions, "
        f"{len(kb.insights())} insights, {len(kb.patterns)} patterns.",
        "",
        f"`verifier supported` is a/b: a verifier checked {', '.join(VERDICT_COVERS)} of b insights against their "
        "sources and found a of them supported. When b is below the `insights` column, the rest were not checked, "
        "or their source could not be read (shown as unreadable).",
        "",
        "`what separated the top` is the surveyor's own summary and no verdict covers it, so it can repeat a claim that a "
        "verdict corrected. `python3 tools/kaggle_kb.py show <slug>` prints the insights with their verdicts.",
        "",
        "| competition | title | year | domains | tasks | teams | solutions | insights | verifier supported "
        "| what separated the top |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for rec in by_recency(kb):
        verdicts = [kb.verdict(insight["id"]) for insight in rec["insights"] if rec["slug"] in kb.verified_slugs]
        # unverifiable は「出典を読めなかった」なので、照合した件数には数えない
        checked = [verdict for verdict in verdicts if verdict and verdict != "unverifiable"]
        supported = f"{checked.count('supported')}/{len(checked)}" if checked else "not checked"
        if "stale" in checked:
            supported += f" ({checked.count('stale')} stale)"
        if unread := verdicts.count("unverifiable"):
            supported += f" ({unread} unreadable)"
        lines.append(
            "| "
            + " | ".join(
                cell(value)
                for value in (
                    f"[{rec['slug']}](competitions/{rec['slug']}.json)",
                    rec["title"],
                    rec["year"],
                    ", ".join(rec["domains"]),
                    ", ".join(rec["task_types"]),
                    rec["n_teams"] or "",
                    len(rec["solutions"]),
                    len(rec["insights"]),
                    supported,
                    rec["what_separated_top"],
                )
            )
            + " |"
        )
    return "\n".join(lines) + "\n"


def skipped_files(kb: Kb) -> dict[Path, str]:
    """Each file that load() rejected, with the first problem it found there.

    Part of such a file can still be in use: the valid checks of a verification file, and the valid rows of a queue file.
    """
    problems: dict[Path, str] = {}
    for path, problem in kb.errors:
        problems.setdefault(path, problem)
    return problems


def report_skipped_files(problems: dict[Path, str], stream: TextIO | None = None) -> int:
    """Name each file that an answer leaves out, on stdout by default. Returns the exit code of the command."""
    for path, problem in sorted(problems.items()):
        print(f"skipped all or part of {path}: {problem}", file=stream)
    return 1 if problems else 0


def cmd_index(kb: Kb, args: argparse.Namespace) -> int:
    path = kb.root / "INDEX.md"
    expected = index_markdown(kb)
    if args.check:
        if not path.exists() or path.read_text(encoding="utf-8") != expected:
            print(f"{path} is out of date. Run: python3 tools/kaggle_kb.py index")
            return 1
    else:
        path.write_text(expected, encoding="utf-8")
        if args.list_files:
            print("\n".join(str(file) for file in [path, *kb.files]))
            return 0
        print(f"wrote {path}")
    return report_skipped_files(skipped_files(kb))


def cmd_stats(kb: Kb, args: argparse.Namespace) -> int:
    warn_of_missing_files(kb)
    records = list(kb.competitions.values())
    insights = [insight for rec in records for insight in rec["insights"]]
    indexed = {row["slug"] for row in kb.queue}
    stats = {
        "competitions": len(records),
        "solutions": sum(len(rec["solutions"]) for rec in records),
        "insights": len(insights),
        "patterns": len(kb.patterns),
        "by_domain": dict(Counter(domain for rec in records for domain in dict.fromkeys(rec["domains"])).most_common()),
        "by_year": dict(sorted(Counter(rec["year"] for rec in records).items())),
        "by_category": dict(Counter(insight["category"] for insight in insights).most_common()),
        "by_gap_type": dict(Counter(insight["gap_type"] for insight in insights).most_common()),
        "by_contrast_basis": dict(Counter(insight["contrast_basis"] for insight in insights).most_common()),
        "by_evidence_level": dict(Counter(insight["evidence_level"] for insight in insights).most_common()),
        "verification": {
            "competitions_checked": len(kb.verified_slugs),
            "by_verdict": dict(Counter(kb.verdict(insight_id) for insight_id in kb.verifications).most_common()),
        },
        "queue": {
            "indexed": len(indexed),
            "surveyed": len(indexed & set(kb.competitions)),
            "blocked": len(indexed & set(kb.blocked) - kb.recorded),
        },
    }
    if args.json:
        print(json.dumps(stats, indent=2))
        return 0
    for key, value in stats.items():
        if isinstance(value, dict):
            print(f"{key}:")
            for name, count in value.items():
                print(f"  {name}: {count}")
        else:
            print(f"{key}: {value}")
    return 0


def competition_records(kb: Kb) -> Iterable[dict]:
    for rec in kb.competitions.values():
        survey = rec["survey"]
        yield {
            "leaderboard_note": None,
            **rec,
            "survey_date": survey["date"],
            "survey_model": survey["model"],
            "sources_fetched": survey["sources_fetched"],
            "limitations": survey["limitations"],
        }


def facet_rows(kb: Kb) -> Iterable[dict]:
    for rec in kb.competitions.values():
        for facet, key in (("domain", "domains"), ("task_type", "task_types"), ("trait", "traits")):
            for value in rec[key]:
                yield {"slug": rec["slug"], "facet": facet, "value": value}


def solution_records(kb: Kb) -> Iterable[dict]:
    for rec in kb.competitions.values():
        for solution in rec["solutions"]:
            yield {"score": None, "what_didnt_work": [], "stack": [], **solution, "slug": rec["slug"]}


def insight_records(kb: Kb) -> Iterable[dict]:
    for insight_id, insight in kb.insights().items():
        verification = kb.verifications.get(insight_id, {})
        yield {
            **insight,
            "slug": insight_id.split("/")[0],
            "verdict": verification.get("verdict", "not checked"),
            "verdict_when_checked": verification.get("verdict_when_checked"),
            "verdict_note": verification.get("note"),
            "verdict_url": verification.get("url"),
            "verdict_date": verification.get("date"),
            "verdict_model": verification.get("model"),
        }


def pattern_records(kb: Kb) -> Iterable[dict]:
    for pattern in kb.patterns.values():
        categories = ", ".join(dict.fromkeys(pattern["categories"]))
        yield {**pattern, "primary_category": pattern["categories"][0], "categories": categories}


def item_rows(records: Iterable[dict], owner: str, key: str, column: str) -> Iterable[dict]:
    """One row per item of the list under `key`: the id of its record, its position from 1, and the item."""
    for record in records:
        for position, item in enumerate(record[key], 1):
            yield {owner: record["id"], "position": position, column: item}


def evidence_rows(records: Iterable[dict], owner: str) -> Iterable[dict]:
    for row in item_rows(records, owner, "evidence", "evidence"):
        yield {"quote": None, "note": None, **row["evidence"], **row}


def point_rows(kb: Kb) -> Iterable[dict]:
    for kind, key in (("key_point", "key_points"), ("what_didnt_work", "what_didnt_work"), ("stack", "stack")):
        for row in item_rows(solution_records(kb), "solution_id", key, "text"):
            yield {**row, "kind": kind}


def source_rows(kb: Kb) -> Iterable[dict]:
    competitions = ({**rec, "id": slug} for slug, rec in kb.competitions.items())
    for owner_kind, records in (("competition", competitions), ("solution", solution_records(kb))):
        for row in item_rows(records, "owner_id", "sources", "source"):
            yield {"note": None, **row["source"], **row, "owner_kind": owner_kind}


def taxonomy_rows(kb: Kb) -> Iterable[dict]:
    for name, entry in kb.vocab.items():
        if isinstance(entry, dict):
            for key, description in entry.items():
                yield {"vocabulary": name, "key": key, "description": description}


def plain_rank(rank: str) -> str:
    """Write a rank in ASCII digits without leading zeros. int() refuses a text of more than 4300 digits."""
    return "".join(str(unicodedata.decimal(digit)) for digit in rank).lstrip("0")


def queue_rows(kb: Kb) -> Iterable[dict]:
    """The survey queue. An invalid record counts as recorded, because `queue` does not offer its competition either."""
    for row in kb.queue:
        blocked = kb.blocked.get(row["slug"])
        yield {
            "metric": None,
            **row,
            "write_ups": len({plain_rank(rank) for rank in row["solution_ranks"] if rank.isdecimal()}),
            "status": "recorded" if row["slug"] in kb.recorded else "blocked" if blocked else "queued",
            "blocked_reason": blocked["reason"] if blocked else None,
        }


def left_out_of_the_database(kb: Kb) -> dict[Path, str]:
    return {**skipped_files(kb), **kb.missing}


def skipped_rows(kb: Kb) -> Iterable[dict]:
    for path, problem in left_out_of_the_database(kb).items():
        yield {"file": path.relative_to(kb.root).as_posix(), "problem": problem}


# Someone who opens the database in another program sees the schema and no README, so the schema says how far a verdict
# reaches. SQLite keeps these comments in sqlite_master.
VERDICT_REACH = f"judges {', '.join(VERDICT_COVERS)} of the insight"
NO_VERDICT = "/* the surveyor's summary, no verdict covers it */"
SUMMARY_COLUMNS = ", ".join(f"{name} TEXT {NO_VERDICT}" for name in OUTSIDE_VERDICTS if name != "solutions")

# Each table of the database: its columns, and the rows as dicts. A row may hold keys that are not columns.
TABLES: dict[str, tuple[str, Callable[[Kb], Iterable[dict]]]] = {
    "competitions": (
        "slug TEXT PRIMARY KEY, title TEXT, url TEXT, year INTEGER, kind TEXT, metric TEXT, n_teams INTEGER, "
        f"summary TEXT, {SUMMARY_COLUMNS}, survey_date TEXT, survey_model TEXT, sources_fetched INTEGER, "
        "limitations TEXT",
        competition_records,
    ),
    "competition_facets": ("slug TEXT, facet TEXT, value TEXT", facet_rows),
    "solutions": (
        f"{NO_VERDICT} id TEXT PRIMARY KEY, slug TEXT, rank INTEGER, team TEXT, medal TEXT, score TEXT, summary TEXT",
        solution_records,
    ),
    "solution_points": (f"{NO_VERDICT} solution_id TEXT, kind TEXT, position INTEGER, text TEXT", point_rows),
    "sources": (
        "owner_kind TEXT, owner_id TEXT, position INTEGER, url TEXT, kind TEXT, access TEXT, note TEXT",
        source_rows,
    ),
    "insights": (
        "id TEXT PRIMARY KEY, slug TEXT, title TEXT, category TEXT, gap_type TEXT, winners_did TEXT, field_did TEXT, "
        "contrast_basis TEXT, why_it_mattered TEXT, impact TEXT, transfer TEXT, evidence_level TEXT, confidence TEXT, "
        f"verdict TEXT /* {VERDICT_REACH}, and field_did only where verdict_note says so */, "
        "verdict_when_checked TEXT /* what the verifier said, kept when verdict turns stale */, verdict_note TEXT, "
        "verdict_url TEXT, verdict_date TEXT, verdict_model TEXT",
        insight_records,
    ),
    "insight_ranks": (
        "insight_id TEXT, rank INTEGER",
        lambda kb: item_rows(insight_records(kb), "insight_id", "ranks", "rank"),
    ),
    "insight_tags": (
        "insight_id TEXT, tag TEXT",
        lambda kb: item_rows(insight_records(kb), "insight_id", "tags", "tag"),
    ),
    "insight_evidence": (
        "insight_id TEXT, position INTEGER, url TEXT, quote TEXT, note TEXT",
        lambda kb: evidence_rows(insight_records(kb), "insight_id"),
    ),
    "patterns": (
        "id TEXT PRIMARY KEY, title TEXT, statement TEXT, applies_when TEXT, anti_pattern TEXT, primary_category TEXT, "
        "categories TEXT",
        pattern_records,
    ),
    "pattern_steps": (
        "pattern_id TEXT, position INTEGER, text TEXT",
        lambda kb: item_rows(pattern_records(kb), "pattern_id", "how_to_apply", "text"),
    ),
    "pattern_categories": (
        "pattern_id TEXT, position INTEGER, category TEXT",
        lambda kb: item_rows(kb.patterns.values(), "pattern_id", "categories", "category"),
    ),
    "pattern_domains": (
        "pattern_id TEXT, domain TEXT",
        lambda kb: item_rows(pattern_records(kb), "pattern_id", "domains", "domain"),
    ),
    "pattern_insights": (
        "pattern_id TEXT, insight_id TEXT",
        lambda kb: item_rows(pattern_records(kb), "pattern_id", "supporting_insights", "insight_id"),
    ),
    "pattern_evidence": (
        "pattern_id TEXT, position INTEGER, url TEXT, note TEXT",
        lambda kb: evidence_rows(pattern_records(kb), "pattern_id"),
    ),
    "pattern_tags": (
        "pattern_id TEXT, tag TEXT",
        lambda kb: item_rows(pattern_records(kb), "pattern_id", "tags", "tag"),
    ),
    "taxonomy": ("vocabulary TEXT, key TEXT, description TEXT", taxonomy_rows),
    "queue": (
        "slug TEXT PRIMARY KEY, title TEXT, year INTEGER, kind TEXT, teams INTEGER, metric TEXT, write_ups INTEGER, "
        "status TEXT, blocked_reason TEXT",
        queue_rows,
    ),
    "skipped_files": ("file TEXT PRIMARY KEY, problem TEXT", skipped_rows),
}

# A heuristic is a when-then rule that a competitor can act on. Patterns and insights both state one.
VIEWS = {
    "heuristic_competitions": """
        SELECT DISTINCT 'pattern' AS level, pattern_insights.pattern_id AS id, insights.slug AS slug
        FROM pattern_insights JOIN insights ON insights.id = pattern_insights.insight_id
        UNION ALL
        SELECT 'insight', id, slug FROM insights""",
    "heuristic_categories": """
        SELECT DISTINCT 'pattern' AS level, pattern_id AS id, category FROM pattern_categories
        UNION ALL
        SELECT 'insight', id, category FROM insights""",
    # A pattern that names no domain applies to every domain, as pattern_docs() tells search.
    "heuristic_domains": """
        SELECT 'pattern' AS level, pattern_id AS id, domain FROM pattern_domains
        UNION ALL
        SELECT 'pattern', patterns.id, taxonomy.key FROM patterns JOIN taxonomy ON taxonomy.vocabulary = 'domains'
        WHERE patterns.id NOT IN (SELECT pattern_id FROM pattern_domains)
        UNION ALL
        SELECT 'insight', insights.id, facets.value FROM insights JOIN competition_facets AS facets
        ON facets.slug = insights.slug AND facets.facet = 'domain'""",
    "heuristics": f"""
        SELECT 'pattern' AS level, id, primary_category, categories, title, statement AS rule, applies_when,
            anti_pattern, NULL AS field_did, NULL AS contrast_basis, NULL AS impact, NULL AS slug,
            (SELECT COUNT(*) FROM heuristic_competitions AS behind
                WHERE behind.level = 'pattern' AND behind.id = patterns.id) AS competitions,
            (SELECT COUNT(*) FROM pattern_evidence WHERE pattern_id = patterns.id) AS outside_evidence,
            NULL AS evidence_level, NULL AS confidence, 'not checked' AS verdict /* {VERDICT_REACH}, not the rule */
        FROM patterns
        UNION ALL
        SELECT 'insight', id, category, category, title, transfer, NULL, NULL, field_did, contrast_basis, impact, slug,
            1, NULL, evidence_level, confidence, verdict
        FROM insights""",
}

# A database file carries both numbers in its header. The id spells KgKB and lets build-db recognize its own files.
APPLICATION_ID = 0x4B674B42
SCHEMA_VERSION = 1


@contextmanager
def build_database(kb: Kb) -> Iterator[sqlite3.Connection]:
    """Load a Kb into a new in-memory SQLite database, as TABLES and VIEWS define it, and close it afterwards.

    Rows go in sorted. SQLite still promises no order to a statement without ORDER BY. A value that a record lists
    twice is one row, so a join does not count it twice. A table with `position` keeps both.
    """
    with closing(sqlite3.connect(":memory:")) as database:
        for name, (columns, rows_of) in TABLES.items():
            database.execute(f"CREATE TABLE {name} ({columns})")
            keys = [column[0] for column in database.execute(f"SELECT * FROM {name}").description]
            rows = sorted({tuple(row[key] for key in keys) for row in rows_of(kb)})
            database.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(keys))})", rows)
        for name, statement in VIEWS.items():
            database.execute(f"CREATE VIEW {name} AS {statement}")
        database.execute(f"PRAGMA application_id = {APPLICATION_ID}")
        database.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        database.commit()
        yield database


def written_by_build_db(path: Path) -> bool:
    """Read the SQLite header itself. Opening the file as a database could change it or the files beside it."""
    if not path.is_file():
        return False
    with path.open("rb") as file:
        header = file.read(72)
    return header.startswith(b"SQLite format 3\0") and header[68:] == APPLICATION_ID.to_bytes(4, "big")


def reason_not_to_write(target: Path) -> str | None:
    if not target.parent.is_dir():
        return f"the directory {target.parent} does not exist"
    if target.exists() and not written_by_build_db(target):
        return f"{target} exists and build-db did not write it. Name another path"
    for ending in ("-wal", "-journal"):
        leftover = target.with_name(target.name + ending)
        if leftover.exists():
            return (
                f"{leftover} holds changes that another program made to the database, and SQLite would apply them to "
                "the new one. Close that program, or delete both files"
            )
    return None


def write_database(database: sqlite3.Connection, target: Path) -> str | None:
    """Put a complete file in place in one step. A build that is killed leaves a file that .gitignore covers.

    Returns why it left the target alone when another program came to use it in the meantime.
    """
    temporary = target.with_name(f".{uuid.uuid4().hex}-{target.name}")
    try:
        with closing(sqlite3.connect(temporary)) as file:
            file.execute("PRAGMA journal_mode = MEMORY")  # a journal file would outlive a write that fails
            database.backup(file)
        problem = reason_not_to_write(target)
        if problem is None:
            os.replace(temporary, target)
        return problem
    finally:
        temporary.unlink(missing_ok=True)


def cmd_build_db(kb: Kb, args: argparse.Namespace) -> int:
    target = (args.out or kb.root / "kaggle_kb.sqlite").resolve()
    counts = []
    try:
        problem = reason_not_to_write(target)
        if problem is None:
            with build_database(kb) as database:
                problem = write_database(database, target)
                for name in ("competitions", "solutions", "insights", "patterns", "heuristics"):
                    counts.append(f"{database.execute(f'SELECT COUNT(*) FROM {name}').fetchone()[0]} {name}")
    except (OSError, sqlite3.Error) as exc:
        problem = f"cannot write {target}: {exc}"
    if problem:
        print(f"--out: {problem}", file=sys.stderr)
        return 2
    print(f"wrote {target}: {', '.join(counts)}")
    return report_skipped_files(left_out_of_the_database(kb))


READING = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}


def tab_separated(row: Iterable[object]) -> str:
    return "\t".join("" if value is None else re.sub(r"[\t\r\n]", " ", str(value)) for value in row)


STATEMENT_SECONDS = 30
TEXT_ROWS = 50
# The unit of these three is one ASCII character, not one byte of memory. A result costs the characters of its cells,
# for JSON also those of its column names on every row, and a fixed charge per row and per cell. About 100,000 rows of
# one short column reach RESULT_SIZE. Measured as the peak memory (ru_maxrss) of `sql --json` on Python 3.9, which takes
# more than 3.14 and more than text output: an ASCII character takes about 4 bytes from reading to printing.
RESULT_SIZE = 20_000_000  # the costliest character, a control character that JSON escapes, takes 20 bytes: 400 MB
ROW_SIZE = 100  # a row takes 400 bytes besides its cells
CELL_SIZE = 100  # a cell takes 230 bytes when it is empty and 270 when it is a number of 4 digits


class ResultTooLarge(Exception):
    pass


def size_in_memory(row: tuple) -> int:
    """Estimate the memory that a row takes. In a row of short cells, the text is the smallest part of it."""
    return ROW_SIZE + sum(CELL_SIZE + len(cell if isinstance(cell, (str, bytes)) else str(cell)) for cell in row)


def run_statement(
    database: sqlite3.Connection, statement: str, limit: int | None, as_json: bool
) -> tuple[list[str], list[tuple], int]:
    """Run one statement that only reads. Returns its column names, its first `limit` rows (all when None), and how
    many rows are left. Raises ResultTooLarge when the size_in_memory of the rows to return passes RESULT_SIZE, or when
    SQLite refuses a value or a row as too long. JSON repeats the column names on every row, so there they count for
    every row. SQLITE_LIMIT_LENGTH stays at its default: under a lower one, printf() of SQLite 3.51.0 returns NULL
    without an error.

    SQLite works in C, where Python does not see a Ctrl-C. The progress handler returns to Python every 10,000
    steps. A Ctrl-C raised there reaches this function as an "interrupted" error, like the end of the time limit.
    """
    deadline = time.monotonic() + STATEMENT_SECONDS
    database.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in READING else sqlite3.SQLITE_DENY)
    database.set_progress_handler(lambda: time.monotonic() > deadline, 10_000)
    try:
        cursor = database.execute(statement)
        names = [column[0] for column in cursor.description or ()]
        repeated = sum(map(len, names)) if as_json else 0
        rows, held = [], 0
        for row in islice(cursor, limit):
            held += size_in_memory(row) + repeated
            if held > RESULT_SIZE:
                raise ResultTooLarge(
                    "the result is too large to print. sql prints at most about "
                    f"{RESULT_SIZE // (ROW_SIZE + CELL_SIZE):,} rows of one short column, and fewer rows when they "
                    "have more columns, longer values, or, with --json, longer column names. Add a LIMIT or select fewer "
                    "columns. To export everything, run build-db and read the file with another program"
                )
            rows.append(row)
        return names, rows, sum(1 for _ in cursor)
    except sqlite3.DataError as exc:
        raise ResultTooLarge(
            "SQLite refused a value or a row that is too long for it. Select fewer or shorter columns"
        ) from exc
    except sqlite3.OperationalError as exc:
        if str(exc) != "interrupted":
            raise
        if time.monotonic() > deadline:
            raise TimeoutError(
                f"stopped after {STATEMENT_SECONDS} seconds, which is the limit for a statement"
            ) from exc
        raise KeyboardInterrupt from exc


def cmd_sql(kb: Kb, args: argparse.Namespace) -> int:
    def refuse(problem: str, code: int = 2) -> int:
        print(f"statement: {problem}", file=sys.stderr)
        return code

    problems: list[str] = []
    storable(args.statement, "statement", problems)
    if problems:
        print(problems[0], file=sys.stderr)
        return 2
    warn_of_missing_files(kb)
    limit = args.limit if args.json else args.limit or TEXT_ROWS
    try:
        with build_database(kb) as database:
            names, rows, left = run_statement(database, args.statement, limit, args.json)
        problem = "" if names else "it returns no columns"
    except KeyboardInterrupt:
        return refuse("stopped by Ctrl-C", 130)
    except (TimeoutError, ResultTooLarge) as exc:
        return refuse(str(exc))
    except (sqlite3.Error, sqlite3.Warning) as exc:  # Python 3.9 raises Warning for a second statement
        problem = str(exc)
    if problem:
        return refuse(
            f"{problem}. sql runs one statement that only reads, such as SELECT. To list the tables, run: "
            "select name, sql from sqlite_master"
        )
    if not args.json:
        print("\n".join(tab_separated(row) for row in [names, *rows]))
        if left:
            print(f"({left} more rows. Pass --limit {len(rows) + left} or --json to see them all)")
        return 0
    repeated = [name for name, count in Counter(name.lower() for name in names).items() if count > 1]
    if repeated:
        return refuse(
            f"more than one column is named {', '.join(repeated)}, and a JSON object keeps one of them. "
            "Name each column with AS"
        )
    objects = [{name: row[i] for i, name in enumerate(names)} for row in rows]
    try:
        output = json.dumps(objects, indent=2, ensure_ascii=False, default=str, allow_nan=False)
    except ValueError:
        return refuse("it returns an infinite number, which JSON does not have. Leave --json out, or cast it to text")
    print(output)
    if left:
        print(f"{left} more rows. Pass --limit {len(rows) + left}, or no --limit, to print them all", file=sys.stderr)
    return 0


FACET_VOCAB = {
    "domain": "domains",
    "task": "task_types",
    "trait": "traits",
    "category": "categories",
    "gap": "gap_types",
    "min_evidence": "evidence_levels",
}


def add_facet_flags(parser: argparse.ArgumentParser, names: Iterable[str]) -> None:
    for name in names:
        parser.add_argument(f"--{name}", action="append", default=[], help=f"taxonomy.json {FACET_VOCAB[name]} value")


def row_limit(value: str) -> int:
    try:
        number = int(value)
    except ValueError:
        number = 0
    if not 1 <= number <= sys.maxsize:  # islice() takes no larger number
        raise argparse.ArgumentTypeError(f"expected a number from 1 to {sys.maxsize}")
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kaggle_kb.py", description="Search and maintain the Kaggle solutions knowledge base."
    )
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="knowledge base directory")
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser("validate", help="check every record, or only the given files")
    validate.add_argument("paths", nargs="*")
    validate.set_defaults(run=cmd_validate)

    seal = commands.add_parser("seal", help="tie each verdict to the insight text that was verified")
    seal.add_argument("paths", nargs="+", type=Path, help="verification files whose checks are done")
    seal.set_defaults(run=cmd_seal)

    search = commands.add_parser(
        "search",
        help="rank insights, solutions, or patterns for a query",
        epilog="Equal scores, and results without a query, are ordered by newest competition, then slug, then "
        "position in the record. Patterns are ordered by id.",
    )
    search.add_argument("query", nargs="?", help="English technical terms, because the records are in English")
    search.add_argument("--scope", choices=list(SCOPES), default="insights")
    add_facet_flags(search, ("domain", "task", "trait", "category", "gap"))
    search.add_argument("--min-evidence", help="keep insights at this evidence level or better")
    search.add_argument("--verified", action="store_true", help="keep insights whose current verdict is supported")
    search.add_argument("--year-from", type=int)
    search.add_argument("--slug", help="restrict to one competition")
    search.add_argument("--limit", type=int, default=8)
    search.add_argument("--brief", action="store_true", help="one line per hit")
    search.add_argument("--json", action="store_true")
    search.set_defaults(run=cmd_search)

    similar = commands.add_parser("similar", help="find surveyed competitions that resemble a new one")
    add_facet_flags(similar, ("domain", "task", "trait"))
    similar.add_argument("--metric", help="metric name of the new competition")
    similar.add_argument("--limit", type=int, default=5)
    similar.add_argument("--json", action="store_true")
    similar.set_defaults(run=cmd_similar)

    show = commands.add_parser("show", help="print a competition, solution, insight, or pattern by id")
    show.add_argument("id")
    show.add_argument("--json", action="store_true")
    show.set_defaults(run=cmd_show)

    queue = commands.add_parser("queue", help="list indexed competitions that have no record yet")
    queue.add_argument("--limit", type=int, default=20)
    queue.add_argument("--per-year", type=int, help="take at most this many competitions from each year")
    queue.add_argument("--exclude", nargs="*", default=[], help="slugs to leave out, such as ones being surveyed now")
    queue.add_argument("--json", action="store_true")
    queue.set_defaults(run=cmd_queue)

    index = commands.add_parser("index", help="regenerate INDEX.md")
    index.add_argument("--check", action="store_true", help="exit 1 when INDEX.md is out of date or a file is invalid")
    index.add_argument(
        "--list-files",
        action="store_true",
        help="print INDEX.md and the valid files it was built from, and exit 0 although invalid ones were left out",
    )
    index.set_defaults(run=cmd_index)

    stats = commands.add_parser("stats", help="count records by facet")
    stats.add_argument("--json", action="store_true")
    stats.set_defaults(run=cmd_stats)

    build_db = commands.add_parser("build-db", help="write the knowledge base to an SQLite file")
    build_db.add_argument(
        "--out",
        type=Path,
        help="file to write, or to replace if build-db wrote it (default: kaggle_kb.sqlite in the knowledge base)",
    )
    build_db.set_defaults(run=cmd_build_db)

    sql = commands.add_parser("sql", help="run one reading SQL statement on a database built from the current files")
    sql.add_argument("statement", help="such as: select * from heuristics where id = 'birdclef-2024/i1'")
    sql.add_argument("--json", action="store_true")
    sql.add_argument(
        "--limit",
        type=row_limit,
        help=f"print at most this many rows (default: {TEXT_ROWS}, or every row with --json)",
    )
    sql.set_defaults(run=cmd_sql)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not (args.root / "taxonomy.json").is_file():
        print(f"{args.root}/taxonomy.json not found. Pass the knowledge base directory with --root.", file=sys.stderr)
        return 2
    vocab, taxonomy_errors = read_taxonomy(args.root)
    if taxonomy_errors:
        print("\n".join(f"{args.root}/taxonomy.json: {message}" for message in taxonomy_errors), file=sys.stderr)
        return 2
    kb = load(args.root, vocab)
    for flag, vocab_name in FACET_VOCAB.items():
        value = getattr(args, flag, None)
        for item in value if isinstance(value, list) else [value] if value else []:
            if item not in kb.vocab[vocab_name]:
                parser.error(f"--{flag.replace('_', '-')}: {item!r} is not one of {', '.join(kb.vocab[vocab_name])}")
    if args.command == "search":
        for flag in sorted(set().union(*SCOPE_FILTERS.values()) - SCOPE_FILTERS[args.scope]):
            if getattr(args, flag):
                parser.error(f"--{flag.replace('_', '-')} does not apply to --scope {args.scope}")
        if args.slug and args.slug not in kb.competitions:
            other_case = [slug for slug in kb.recorded if slug.lower() == args.slug.lower()]
            if args.slug in kb.recorded:
                problem = "is invalid. Run: python3 tools/kaggle_kb.py validate"
            elif other_case:
                problem = f"does not exist. Did you mean {other_case[0]!r}?"
            else:
                problem = "does not exist"
            parser.error(f"--slug: the record {args.slug!r} {problem}")
    for flag in ("query", "metric"):
        value = getattr(args, flag, None)
        if value is not None and not tokenize(value):
            parser.error(f"{flag}: {value!r} has no searchable word. Records are in English, so use English terms")
    if not kb.competitions:
        print(f"warning: no valid competition record under {args.root}/competitions", file=sys.stderr)
    if kb.errors and args.command not in ("validate", "seal"):
        files = len(kb.invalid_files())
        print(
            f"warning: skipped all or part of {files} invalid files. Run: python3 tools/kaggle_kb.py validate",
            file=sys.stderr,
        )
    return args.run(kb, args)


if __name__ == "__main__":
    sys.exit(main())
