"""Offline consent gate for a deliberately small, normalized JSONL format."""

import argparse
from datetime import date
import stat
import json
import os
from pathlib import Path
import re
import sys


MAX_BYTES = 2 * 1024 * 1024
ROLES = frozenset({"user", "assistant", "tool"})
FIELDS = frozenset({"role", "content"})
COUNTS = frozenset({"records", "dropped_fields", "redacted_bodies", "redaction_count"})
MARKER = "[REDACTED]"

# Drop a matched body rather than risk retaining part of a multiline value.
BODY_RULE = re.compile(
    r"\b(?:user|memory)\.md\b|"
    r"\b(?:api[ _-]?key|(?:access[ _-]?|refresh[ _-]?)token|pass(?:word|phrase)|"
    r"(?:set-)?cookie|authorization|client[ _-]?secret)\b[\"']?\s*[:=]"
    r"|\b(?:bearer|basic)\s+\S"
    r"|\b(?:gh[pousr]_|github_pat_|hf_|sk-)[a-z\d_-]{12,}"
    r"|@[a-z\d.-]{1,253}\.[a-z]{2,63}\b"
    r"|/(?:home|Users)/|[a-z]:\\Users\\"
    # Prefer dropping address-shaped text over retaining malformed identifiers.
    r"|(?:\d{1,3}\.){3}\d{1,3}|(?<!\w)[a-f\d]{0,4}::(?![g-z_])|(?:[a-f\d]{1,4}:){3}[a-f\d]"
    r"|(?:[a-f\d]{2}-){5}[a-f\d]{2}|(?:[a-f\d]{4}\.){2}[a-f\d]{4}"
    r"|\.(?:local|lan|home\.arpa|ts\.net)\b"
    r"|/(?:mnt|media|volumes)/|~[/\\]|\\\\[^\\\s]{1,255}\\"
    r"|-----BEGIN [^\r\n]{0,64}PRIVATE KEY-----",
    re.IGNORECASE,
)

# Separate, conservative check on decoded output; not a second call to the
# redactor. This also blocks some shapes that v0 does not know how to remove.
RESIDUAL_RULE = re.compile(
    r"(?<!\w)(?:memory|user)\s*\.\s*md(?!\w)|"
    r"\b(?:api[\s_-]*key|[a-z]+[\s_-]*token|token|password|passphrase|"
    r"[\w-]*cookie|authorization|client[\s_-]*secret)\s*[\"']?\s*[=:]"
    r"|\b(?:bearer|basic)\s+\S"
    r"|(?<![a-z\d])(?:gh[pousr]_|github_pat_|hf_|sk-)[\w-]{12,}"
    r"|@[^\s@]{1,253}\.[a-z]{2,63}\b|[/\\](?:home|users)[/\\]"
    r"|\d{1,3}(?:\.\d{1,3}){3}|\b[a-f\d]{1,4}::|(?<!\w)::(?=[a-f\d]|\W|$)|[\da-f](?::[\da-f]{1,4}){3}"
    r"|[\da-f]{2}(?:[:-][\da-f]{2}){5}|[\da-f]{4}(?:\.[\da-f]{4}){2}"
    r"|\.(?:ts\.net|home\.arpa|lan|local)(?!\w)"
    r"|[/\\](?:volumes|media|mnt)[/\\]|~[/\\]|\\\\\S"
    r"|-----[^\r\n]{0,64}PRIVATE KEY|\bAKIA[A-Z\d]{16}\b|\beyJ[\w-]+\.[\w-]+\.[\w-]+",
    re.IGNORECASE,
)


class ScrubError(Exception):
    """A fixed diagnostic that cannot include an input value or local path."""


def reject_ambiguous_json(_value):
    raise ValueError("duplicate or non-standard JSON")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            reject_ambiguous_json(key)
        result[key] = value
    return result


def decode(data):
    return json.loads(
        data.decode("utf-8"),
        object_pairs_hook=unique_keys,
        parse_constant=reject_ambiguous_json,
    )


def read_bounded(path):
    if not path.is_file():
        raise ScrubError("expected a regular input file")
    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ScrubError("file exceeds the 2 MiB limit")
    return data


def records(data, *, exact):
    lines = data.removesuffix(b"\n").split(b"\n")
    for number, line in enumerate(lines, 1):
        try:
            row = decode(line)
            if (
                not isinstance(row, dict)
                or (exact and row.keys() != FIELDS)
                or not isinstance(row.get("role"), str)
                or row["role"] not in ROLES
                or not isinstance(row.get("content"), str)
            ):
                raise ValueError
            row["content"].encode("utf-8")  # Reject lone surrogate code points.
        except (ValueError, RecursionError):
            raise ScrubError(f"invalid normalized JSONL at record {number}") from None
        yield row


def redact(body):
    return (MARKER, 1) if BODY_RULE.search(body) else (body, 0)


def checked_summary(data, report):
    if (
        not isinstance(report, dict)
        or report.keys() != COUNTS | {"consent"}
        or report["consent"] is not True
        or any(type(report[key]) is not int or report[key] < 0 for key in COUNTS)
        or not report["redaction_count"]
        or report["redaction_count"]
        != report["dropped_fields"] + report["redacted_bodies"]
    ):
        raise ScrubError("invalid or unconsented counts-only report")
    return {"consent": True, **scan_sanitized(data, report)}


def scan_sanitized(data, counts):
    rows = hits = markers = 0
    for row in records(data, exact=True):
        rows += 1
        markers += row["content"] == MARKER
        hits += sum(1 for _ in RESIDUAL_RULE.finditer(row["content"]))
    if rows != counts["records"] or markers < counts["redacted_bodies"]:
        raise ScrubError("report counts do not match the export")
    return {
        "records": rows,
        "redaction_count": counts["redaction_count"],
        "secret_hits": hits,
    }


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n").encode(
        "utf-8"
    )


def publish(directory, data, report):
    # Only new directories are allowed. Write the report last: a partial pair
    # left by abrupt interruption cannot pass the documented verify command.
    directory.mkdir(mode=0o700)
    created = []
    try:
        for name, payload in (
            ("sessions.jsonl", data),
            ("scrub-report.json", encode(report)),
        ):
            path = directory / name
            fd = os.open(
                path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0),
                0o600,
            )
            created.append(path)
            with os.fdopen(fd, "wb") as target:
                target.write(payload)
    except (OSError, KeyboardInterrupt):
        for path in created:
            path.unlink(missing_ok=True)
        directory.rmdir()
        raise


def prepare(source):
    sanitized = bytearray()
    counts = dict.fromkeys(COUNTS, 0)
    for row in records(read_bounded(source), exact=False):
        content, count = redact(row["content"])
        sanitized.extend(encode({"role": row["role"], "content": content}))
        if len(sanitized) > MAX_BYTES:
            raise ScrubError("export exceeds the 2 MiB limit")
        counts["records"] += 1
        counts["redacted_bodies"] += count
        counts["dropped_fields"] += len(row.keys() - FIELDS)
    counts["redaction_count"] = counts["redacted_bodies"] + counts["dropped_fields"]
    return sanitized, counts


def plan(source):
    sanitized, counts = prepare(source)
    if scan_sanitized(sanitized, counts)["secret_hits"]:
        raise ScrubError("residual sensitive content; nothing written")
    print(json.dumps(counts, sort_keys=True))
    return 0


def export(source, directory, *, consent):
    if consent is not True:
        print("export requires --i-consent; nothing written", file=sys.stderr)
        return 2
    sanitized, counts = prepare(source)
    report = {**counts, "consent": consent}
    if not report["redaction_count"]:
        raise ScrubError("input had no redactions; nothing written")
    if checked_summary(sanitized, report)["secret_hits"]:
        raise ScrubError("residual sensitive content; nothing written")
    publish(directory, sanitized, report)
    return 0


def discover(directory, since):
    """Count candidate files, not episodes. Never open a transcript."""
    try:
        day = date.fromisoformat(since)
        if day.isoformat() != since:
            raise ValueError
    except ValueError:
        raise ScrubError("expected --since YYYY-MM-DD (UTC)") from None
    cutoff = (day - date(1970, 1, 1)).days * 86400 * 10**9
    if not stat.S_ISDIR(directory.lstat().st_mode):
        raise ScrubError("expected a local sessions directory, not a link")
    count = 0
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.name.startswith(".") or not entry.name.endswith(".jsonl"):
                continue
            info = entry.stat(follow_symlinks=False)
            if stat.S_ISREG(info.st_mode) and info.st_mtime_ns >= cutoff:
                count += 1
    print(json.dumps({"candidate_files": count}))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    planner = commands.add_parser(
        "plan", help="preview redaction counts without writing", allow_abbrev=False
    )
    planner.add_argument("--input", required=True, type=Path)
    exporter = commands.add_parser(
        "export", help="write a new local scrubbed pair", allow_abbrev=False
    )
    exporter.add_argument("--input", required=True, type=Path)
    exporter.add_argument("--output-dir", required=True, type=Path)
    exporter.add_argument("--i-consent", action="store_true")
    verifier = commands.add_parser(
        "verify", help="recheck an exported pair locally", allow_abbrev=False
    )
    verifier.add_argument("--input", required=True, type=Path)
    verifier.add_argument("--report", required=True, type=Path)
    finder = commands.add_parser(
        "discover",
        allow_abbrev=False,
        help="count candidate files without opening transcripts",
    )
    finder.add_argument("--harness", choices=["openclaw"], required=True)
    finder.add_argument("--since", required=True, help="inclusive YYYY-MM-DD UTC mtime")
    finder.add_argument("--sessions-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            return plan(args.input)
        if args.command == "export":
            return export(args.input, args.output_dir, consent=args.i_consent)
        if args.command == "discover":
            return discover(args.sessions_dir, args.since)
        summary = checked_summary(
            read_bounded(args.input), decode(read_bounded(args.report))
        )
        print(json.dumps(summary, sort_keys=True))
        return int(bool(summary["secret_hits"]))
    except ScrubError as error:
        print(f"scrub: {error}", file=sys.stderr)
    except OSError:
        detail = " (output directory must be new)" if args.command == "export" else ""
        print(f"scrub: local file error{detail}", file=sys.stderr)
    except (ValueError, RecursionError):
        print("scrub: invalid UTF-8 JSON report", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
