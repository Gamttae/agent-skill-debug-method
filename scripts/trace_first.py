"""Read a log and report the first error, not the last one.

Parses Python tracebacks and generic `Error:` lines in a log file,
extracts the first exception (type, message, deepest frame), and
counts how often each distinct error signature repeats. The first
error is usually the cause; everything after it is usually fallout.

Exit codes: 0 = no errors, 2 = errors found, 1 = usage error.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

FRAME_RE = re.compile(r'^\s*File "([^"]+)", line (\d+), in (\S+)', re.MULTILINE)
TRACEBACK_START = "Traceback (most recent call last):"
EXCEPTION_RE = re.compile(r"^([A-Za-z_][\w.]*?(?:Error|Exception|Warning|Failure|Timeout|Interrupt|Panic|Abort))(?:: (.*))?$")


def parse_traceback_blocks(text: str) -> list[dict]:
    """Each Python traceback block: exception + deepest frame.

    The exception line is the first non-indented, non-empty line after
    the last frame -- source lines are indented, the exception is not.
    """
    blocks: list[dict] = []
    starts = [m.start() for m in re.finditer(re.escape(TRACEBACK_START), text)]
    for i, start in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(text)
        chunk = text[start:end]
        frames = FRAME_RE.findall(chunk)
        lines = chunk.splitlines()
        exception_line = ""
        last_frame_idx = -1
        for idx, line in enumerate(lines):
            if FRAME_RE.match(line):
                last_frame_idx = idx
        for line in lines[last_frame_idx + 1:]:
            if line.strip() and not line.startswith((" ", "\t")):
                exception_line = line.strip()
                break
        match = EXCEPTION_RE.match(exception_line)
        blocks.append(
            {
                "type": match.group(1) if match else exception_line,
                "message": (match.group(2) or "") if match else "",
                "file": frames[-1][0] if frames else "",
                "line": int(frames[-1][1]) if frames else 0,
                "function": frames[-1][2] if frames else "",
                "frames": len(frames),
            }
        )
    return blocks


def parse_error_lines(text: str) -> list[dict]:
    """Generic error lines that are not part of a traceback block."""
    found: list[dict] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or TRACEBACK_START in stripped:
            continue
        if re.search(r"\b(?:ERROR|Error|FATAL|Fatal|CRITICAL)\b", stripped):
            found.append(
                {
                    "type": "log-error",
                    "message": stripped,
                    "file": "",
                    "line": 0,
                    "function": "",
                    "frames": 0,
                }
            )
    return found


def analyze(text: str) -> dict:
    blocks = parse_traceback_blocks(text)
    errors = blocks if blocks else parse_error_lines(text)
    counts: dict[str, int] = {}
    for error in errors:
        key = f"{error['type']}: {error['message']}" if error["message"] else error["type"]
        counts[key] = counts.get(key, 0) + 1
    repeated = sorted(counts.items(), key=lambda item: -item[1])
    return {
        "total": len(errors),
        "first": errors[0] if errors else None,
        "repeated": [{"signature": key, "count": count} for key, count in repeated],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="trace-first",
        description="Report the first error in a log, and how often each error repeats.",
    )
    parser.add_argument("log", help="path to the log file")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    path = pathlib.Path(args.log)
    if not path.is_file():
        print(f"trace-first: not a file: {args.log}", file=sys.stderr)
        return 1
    report = analyze(path.read_text(errors="ignore"))

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        if not report["first"]:
            print("No errors found.")
        else:
            first = report["first"]
            location = f"{first['file']}:{first['line']}" if first["file"] else "unknown location"
            print(f"First error: {first['type']}: {first['message']}")
            print(f"Location: {location} in {first['function'] or '?'}" if first["file"] else "Location: unknown")
            for item in report["repeated"]:
                print(f"  {item['count']}x  {item['signature']}")
            print(f"{report['total']} error(s) in total")
    return 2 if report["total"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
