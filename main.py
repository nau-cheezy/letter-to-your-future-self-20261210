#!/usr/bin/env python3
"""Write the competition entry letter to $MAKEFUN_OUTPUT_DIR/entry.txt.

Reads letter.txt next to this script (falling back to the letter on
stdin when letter.txt is absent, e.g. at scoring time), validates it
(UTF-8, 1-2000 characters, no control characters except newline, at
least 3 non-empty lines: a greeting, a body and a sign-off), and
copies it to the output directory (default /output) with mode 0644.
The output is the letter with surrounding newlines stripped plus a
single trailing newline. On invalid input, exits 1 and writes no file.

Why these checks, in this order: the length gate comes first so an
over-long paste fails fast; the line-count gate then proves the text
is shaped like a letter (greeting, body, sign-off) rather than a
one-line slogan; the control-character gate last, because a stray
control byte is the kind of thing that only shows up after the first
two gates pass. Nothing is written until every gate passes, so a bad
letter can never leave a stale entry.txt behind in the output
directory. The byte check after writing exists because the score is
read from that file, not from memory: what lands on disk is what
counts, so the script re-reads the disk and compares.
"""

import os
import sys
from pathlib import Path

MIN_LEN = 1
MAX_LEN = 2000
MIN_LINES = 3


def _read_letter(here: Path) -> str:
    src = here / "letter.txt"
    if src.exists():
        return src.read_text(encoding="utf-8")
    data = sys.stdin.read()
    if not data:
        raise OSError("letter.txt not found and stdin is empty")
    return data


def main() -> int:
    here = Path(__file__).resolve().parent
    try:
        text = _read_letter(here)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: cannot read letter: {exc}", file=sys.stderr)
        return 1

    # Count the letter as the reader sees it: surrounding blank lines
    # are not part of the letter, so strip them before measuring.
    letter = text.strip("\n")
    if not (MIN_LEN <= len(letter) <= MAX_LEN):
        print(f"error: letter must be 1-2000 characters, got {len(letter)}",
              file=sys.stderr)
        return 1
    # A letter needs a shape: greeting, body, sign-off. Blank lines
    # between paragraphs are fine, but fewer than three lines with
    # actual words is not a letter.
    lines = [line for line in letter.splitlines() if line.strip()]
    if len(lines) < MIN_LINES:
        print(f"error: letter needs at least {MIN_LINES} non-empty lines, "
              f"got {len(lines)}", file=sys.stderr)
        return 1
    # Control characters (other than the newlines that separate the
    # paragraphs) have no place in a letter. Tab is a control
    # character too (ord 9): a pasted letter with tabs would fail
    # here on purpose, so the writer fixes the source instead of
    # shipping invisible bytes to the grader.
    if any(ord(ch) < 32 and ch != "\n" for ch in letter):
        print("error: letter must not contain control characters",
              file=sys.stderr)
        return 1

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "entry.txt"
        out_path.write_text(letter + "\n", encoding="utf-8")
        os.chmod(out_path, 0o644)
        # Verify what was written before reporting success.
        if out_path.read_bytes() != (letter + "\n").encode("utf-8"):
            print("error: verification of written entry failed",
                  file=sys.stderr)
            return 1
    except OSError as exc:
        print(f"error: cannot write output: {exc}", file=sys.stderr)
        return 1

    print(f"wrote {out_path} ({len(letter)} characters, "
          f"{len(lines)} non-empty lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
