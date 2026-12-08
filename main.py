"""The Office One-Liner Open -- entry writer.

This module produces exactly one piece of output: a single joke about
office life, written to ``entry.txt`` inside the output directory. The
competition's gate reads that file back as UTF-8 text of 1 to 280
characters, not only whitespace, so the writer validates the line
before it writes anything.

How the joke is built
---------------------
The line works in two beats. The first beat sets up a genuine workplace
problem: an employee admits, out loud, that he is burned out. That is a
real thing a real coworker would say, and it asks the boss for care.
The second beat is the boss's reply, which "solves" the problem without
solving it at all: he slides the deadline to Friday -- a move that
changes nothing about the workload -- and then rebrands the slide as a
wellness program. The laugh lands on the gap between what the employee
asked for (rest) and what the boss offers (a calendar edit plus a
corporate buzzword). Nothing in the line is a stock meeting phrase;
the humour comes from the boss treating a human problem as a
scheduling problem and dressing the result up as care.

Why the program looks the way it does
--------------------------------------
The joke itself is fixed text held in one named constant, so the words
the judge sees can never drift between runs. A validation step checks
the constant against the competition's gate (length, single line, not
only whitespace) and refuses to write an invalid entry. A separate
step resolves where the file goes: an explicit ``--output`` flag wins,
then the ``MAKEFUN_OUTPUT_DIR`` environment variable the grader sets,
then the default ``/output`` directory. Splitting those jobs into
small functions keeps each one easy to read and to test on its own,
and keeps the whole program deterministic: the same input always
produces the same bytes.

Only the Python standard library is used, and the program runs on
Python 3.13. It writes the entry with no trailing newline, exactly
as the gate expects it.
"""

import argparse
import os
import sys

# ---------------------------------------------------------------------------
# The entry
# ---------------------------------------------------------------------------

# The single joke this program writes. It is 101 characters long, which is
# inside the competition's 1-to-280-character gate, and it is one line with
# no trailing newline.
ENTRY_TEXT = (
    "I told my boss I was burned out, so he pushed my deadline "
    "to Friday and called it a wellness program."
)

# The gate's limits for a valid entry, taken from the competition rules:
# the text must be UTF-8, between 1 and 280 characters, and more than
# just whitespace.
MIN_ENTRY_LENGTH = 1
MAX_ENTRY_LENGTH = 280

# Where the entry goes when nothing else says otherwise, and the name of
# the file the gate reads.
DEFAULT_OUTPUT_DIR = "/output"
ENTRY_FILENAME = "entry.txt"

# The environment variable the grader uses to point the program at its
# output directory.
OUTPUT_DIR_ENV_VAR = "MAKEFUN_OUTPUT_DIR"


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_entry(text):
    """Check *text* against the competition's gate rules.

    The gate accepts UTF-8 text of 1 to 280 characters that is not only
    whitespace. A valid entry must also be a single line, because the
    judge compares one short joke at a time and a line break would split
    it into two pieces.

    Returns a list of human-readable problems; an empty list means the
    text passes every check.
    """
    problems = []

    if not isinstance(text, str):
        problems.append("entry must be a string, got %s" % type(text).__name__)
        return problems

    if len(text) < MIN_ENTRY_LENGTH:
        problems.append(
            "entry is empty; the gate needs at least %d character(s)"
            % MIN_ENTRY_LENGTH
        )

    if len(text) > MAX_ENTRY_LENGTH:
        problems.append(
            "entry is %d characters; the gate allows at most %d"
            % (len(text), MAX_ENTRY_LENGTH)
        )

    if text.strip() == "":
        problems.append("entry is only whitespace; the gate rejects it")

    # A newline (or a carriage return) inside the text would make it more
    # than one line, so reject it rather than write a broken entry.
    if "\n" in text or "\r" in text:
        problems.append("entry must be a single line with no line breaks")

    return problems


# ---------------------------------------------------------------------------
# Output path resolution
# ---------------------------------------------------------------------------

def resolve_output_path(cli_output):
    """Decide the full path of the ``entry.txt`` file to write.

    Precedence, highest first:

    1. The ``--output`` flag passed on the command line.
    2. The ``MAKEFUN_OUTPUT_DIR`` environment variable.
    3. The default directory, ``/output``.

    The chosen value may name either a directory (the usual case, where
    the file becomes ``<directory>/entry.txt``) or a ``.txt`` file path
    directly, which is handy when running the program by hand.
    """
    chosen = cli_output
    if chosen is None or chosen == "":
        chosen = os.environ.get(OUTPUT_DIR_ENV_VAR) or ""
    if chosen == "":
        chosen = DEFAULT_OUTPUT_DIR

    if chosen.endswith(".txt"):
        return chosen
    return os.path.join(chosen, ENTRY_FILENAME)


def ensure_parent_dir(path):
    """Create the parent directory of *path* when it does not exist yet.

    A path with no directory part (a bare filename in the current
    directory) needs no work, so that case is skipped.
    """
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)


# ---------------------------------------------------------------------------
# Writing the entry
# ---------------------------------------------------------------------------

def write_entry(path, text):
    """Validate *text* and write it to *path* exactly as given.

    The file is written as UTF-8 with no newline translation and no
    trailing newline, so the bytes on disk are exactly the bytes of the
    entry. Raises ``ValueError`` with the validation problems when the
    text fails the gate, and writes nothing in that case.
    """
    problems = validate_entry(text)
    if problems:
        raise ValueError("invalid entry: " + "; ".join(problems))

    ensure_parent_dir(path)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------

def parse_args(argv):
    """Parse the command-line arguments for this program.

    ``--output`` names the output directory (or a ``.txt`` file path).
    When it is left out, the ``MAKEFUN_OUTPUT_DIR`` environment variable
    is used, and when that is unset too the program writes to ``/output``.
    """
    parser = argparse.ArgumentParser(
        description=(
            "Write the office one-liner entry to entry.txt "
            "in the output directory."
        )
    )
    parser.add_argument(
        "--output",
        default=None,
        metavar="PATH",
        help=(
            "Output directory (or entry.txt file path). "
            "Defaults to $MAKEFUN_OUTPUT_DIR, else /output."
        ),
    )
    return parser.parse_args(argv)


def main(argv=None):
    """Entry point: resolve the path, validate, and write the entry.

    Returns 0 on success. On failure it prints the reason to standard
    error and returns 1, so a grader or a shell script can tell the run
    apart from a successful one.
    """
    args = parse_args(argv)
    target = resolve_output_path(args.output)
    try:
        write_entry(target, ENTRY_TEXT)
    except (ValueError, OSError) as error:
        print("error: %s" % error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
