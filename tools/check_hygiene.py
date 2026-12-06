#!/usr/bin/env python3
# Copyright (c) 2026 The kirimasim-fmi Authors
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception
"""Check what must not be in the repository.

Only the standard library and git are used, so CI runs this without installing
anything. It needs the whole history: in CI, check out with fetch-depth 0.

- No tracked file, path or commit message names either of two earlier
  simulators (case ignored). The names are assembled from pieces below, so
  that this file does not contain them.
- Every commit's author and committer e-mail is a GitHub noreply address.
  Trailers in messages, such as Co-Authored-By, are not checked.
- No code generated from proto/ is committed: setup.py generates it.

Run it from anywhere: python3 tools/check_hygiene.py. With --self-test it
checks itself against a small repository with planted faults.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

FORBIDDEN_NAMES = ["suki" + "ma" + "sim", "suki" + "ma" + "spice"]
NAME = re.compile("|".join(FORBIDDEN_NAMES).encode(), re.IGNORECASE)
NOREPLY = "@users.noreply.github.com"
GENERATED = re.compile(r"_pb2(_grpc)?\.pyi?$")


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, stdout=subprocess.PIPE).stdout


def check(root):
    root = Path(root).resolve()
    problems = []
    files = [name for name in git(root, "ls-files", "-z").decode("utf-8").split("\0") if name]
    for name in files:
        if NAME.search(name.encode("utf-8")):
            problems.append(f"{name}: the path names an earlier simulator")
        if GENERATED.search(name):
            problems.append(f"{name}: generated code is committed")
        path = root / name
        if path.is_file() and not path.is_symlink():
            data = path.read_bytes()
            for match in NAME.finditer(data):
                line = data.count(b"\n", 0, match.start()) + 1
                problems.append(f"{name}:{line}: names an earlier simulator")

    log = git(root, "log", "--all", "-z", "--format=%H%x1f%ae%x1f%ce%x1f%B").decode("utf-8")
    commits = [entry for entry in log.split("\0") if entry.strip()]
    for entry in commits:
        commit, author, committer, message = entry.strip("\n").split("\x1f", 3)
        for role, email in (("author", author), ("committer", committer)):
            if not email.endswith(NOREPLY):
                problems.append(f"commit {commit[:12]}: the {role} e-mail is not a GitHub noreply address")
        if NAME.search(message.encode("utf-8")):
            problems.append(f"commit {commit[:12]}: the message names an earlier simulator")
    return problems, len(files), len(commits)


def self_test():
    planted = FORBIDDEN_NAMES[0].capitalize()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        git(root, "init", "-q", "-b", "main")
        (root / "clean.md").write_text("Nothing to see.\n", encoding="utf-8")
        (root / "notes.md").write_text(f"one\nthe {planted} API\n", encoding="utf-8")
        (root / "src").mkdir()
        (root / "src" / "fmi3_remote_pb2.py").write_text("# generated\n", encoding="utf-8")
        (root / f"{FORBIDDEN_NAMES[1].upper()}.txt").write_text("x\n", encoding="utf-8")
        git(root, "add", ".")
        good = ["-c", "user.name=a", "-c", "user.email=1+a@users.noreply.github.com"]
        git(root, *good, "commit", "-q", "-m", "Add files\n\nCo-Authored-By: b <b@example.org>")
        git(root, "-c", "user.name=c", "-c", "user.email=c@example.org", "commit", "-q",
            "--allow-empty", "-m", f"Port the {planted} notes")
        problems, files, commits = check(root)
    expected = {
        "notes.md:2: names an earlier simulator",
        "src/fmi3_remote_pb2.py: generated code is committed",
        f"{FORBIDDEN_NAMES[1].upper()}.txt: the path names an earlier simulator",
    }
    found = {p for p in problems if not p.startswith("commit ")}
    by_commit = sorted(p.split(": ", 1)[1] for p in problems if p.startswith("commit "))
    expected_by_commit = ["the author e-mail is not a GitHub noreply address",
                          "the committer e-mail is not a GitHub noreply address",
                          "the message names an earlier simulator"]
    if found != expected or by_commit != expected_by_commit or (files, commits) != (4, 2):
        print("self-test failed:", file=sys.stderr)
        for line in problems:
            print(f"  {line}", file=sys.stderr)
        print(f"{files} files, {commits} commits", file=sys.stderr)
        return 1
    print(f"self-test: the {len(expected) + len(expected_by_commit)} planted faults were found, and nothing else")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--self-test", action="store_true", help="check the checker on planted faults")
    parser.add_argument("root", nargs="?", default=Path(__file__).resolve().parent.parent, type=Path)
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    problems, files, commits = check(args.root)
    for problem in problems:
        print(problem)
    print(f"{files} files and {commits} commits: "
          f"{len(problems) or 'no'} problem{'' if len(problems) == 1 else 's'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
