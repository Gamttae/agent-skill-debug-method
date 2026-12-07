"""Tests for trace-first: traceback parsing, error lines, counting."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from trace_first import analyze, parse_error_lines, parse_traceback_blocks  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

TRACEBACK = """Traceback (most recent call last):
  File "app.py", line 10, in main
    run()
  File "app.py", line 4, in run
    load()
ValueError: bad value
"""

TRACEBACK_WITH_TAIL = TRACEBACK + "2026-12-07 INFO done\n"

TWO_TRACEBACKS = TRACEBACK + """Traceback (most recent call last):
  File "app.py", line 10, in main
    run()
KeyError: 'missing'
"""

LOG_LINES = """2026-12-07 14:00:01 INFO starting
2026-12-07 14:00:02 ERROR connection refused
2026-12-07 14:00:03 INFO retrying
2026-12-07 14:00:04 ERROR connection refused
2026-12-07 14:00:05 FATAL out of memory
"""


def test_parses_exception_type_and_message():
    blocks = parse_traceback_blocks(TRACEBACK)
    assert len(blocks) == 1
    assert blocks[0]["type"] == "ValueError"
    assert blocks[0]["message"] == "bad value"


def test_deepest_frame_is_last():
    blocks = parse_traceback_blocks(TRACEBACK)
    assert blocks[0]["file"] == "app.py"
    assert blocks[0]["line"] == 4
    assert blocks[0]["function"] == "run"
    assert blocks[0]["frames"] == 2


def test_trailing_log_lines_do_not_become_the_exception():
    blocks = parse_traceback_blocks(TRACEBACK_WITH_TAIL)
    assert blocks[0]["type"] == "ValueError"


def test_two_tracebacks_both_parsed():
    blocks = parse_traceback_blocks(TWO_TRACEBACKS)
    assert [b["type"] for b in blocks] == ["ValueError", "KeyError"]


def test_exception_without_message():
    blocks = parse_traceback_blocks(
        "Traceback (most recent call last):\n"
        '  File "a.py", line 1, in <module>\n'
        "    raise SystemExit\n"
        "SystemExit\n"
    )
    assert blocks[0]["type"] == "SystemExit"
    assert blocks[0]["message"] == ""


def test_no_traceback_returns_empty():
    assert parse_traceback_blocks("all fine here\n") == []


def test_error_lines_found():
    errors = parse_error_lines(LOG_LINES)
    assert len(errors) == 3
    assert errors[0]["type"] == "log-error"
    assert "connection refused" in errors[0]["message"]


def test_info_lines_not_errors():
    errors = parse_error_lines("INFO all good\nWARNING low disk\n")
    assert errors == []


def test_analyze_first_is_first_traceback():
    report = analyze(TWO_TRACEBACKS)
    assert report["total"] == 2
    assert report["first"]["type"] == "ValueError"
    assert report["first"]["line"] == 4


def test_analyze_counts_repeated_signatures():
    report = analyze(LOG_LINES)
    assert report["total"] == 3
    by_signature = {item["signature"]: item["count"] for item in report["repeated"]}
    assert by_signature["log-error: 2026-12-07 14:00:02 ERROR connection refused"] == 1
    assert report["repeated"][0]["count"] == 1


def test_analyze_repeated_tracebacks_counted():
    report = analyze(TRACEBACK + TRACEBACK)
    assert report["total"] == 2
    assert report["repeated"][0]["count"] == 2


def test_analyze_clean_log():
    report = analyze("INFO all good\n")
    assert report["total"] == 0
    assert report["first"] is None
    assert report["repeated"] == []


def test_traceback_preferred_over_error_lines():
    report = analyze(TRACEBACK + "ERROR something else\n")
    assert report["total"] == 1
    assert report["first"]["type"] == "ValueError"


def test_cli_text_output(tmp_path):
    log = tmp_path / "app.log"
    log.write_text(TRACEBACK)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "trace_first.py"), str(log)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "First error: ValueError: bad value" in result.stdout
    assert "Location: app.py:4 in run" in result.stdout


def test_cli_clean_log_exits_zero(tmp_path):
    log = tmp_path / "app.log"
    log.write_text("INFO all good\n")
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "trace_first.py"), str(log)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "No errors found." in result.stdout


def test_cli_json_output(tmp_path):
    log = tmp_path / "app.log"
    log.write_text(TWO_TRACEBACKS)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "trace_first.py"), str(log), "--format", "json"],
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    assert data["total"] == 2
    assert data["first"]["type"] == "ValueError"


def test_cli_missing_file_exits_one(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "trace_first.py"), str(tmp_path / "nope.log")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1


def test_cli_repeated_counts_shown(tmp_path):
    log = tmp_path / "app.log"
    log.write_text(TRACEBACK + TRACEBACK)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "trace_first.py"), str(log)],
        capture_output=True,
        text=True,
    )
    assert "2x" in result.stdout
