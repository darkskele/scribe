"""The `scribe` command."""

import argparse
import sys
from pathlib import Path

from scribe import __version__, build, context, hook, todo
from scribe.check import check


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="scribe",
        description="Takes a module from idea to published design, tracks its work, "
        "presents the system as a site, and sets up each piece of coding.",
    )
    p.add_argument("--version", action="version", version=f"scribe {__version__}")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check", help="refuse docs that do not match scribe's schema")
    c.add_argument("repo", nargs="?", default=".", type=Path, help="the repo's root, holding scribe.toml")
    for name, help in (("build", "build the site"), ("serve", "build the site, serve it, rebuild it on every change")):
        b = sub.add_parser(name, help=help)
        b.add_argument("repo", nargs="?", default=".", type=Path, help="the repo's root, holding scribe.toml")
        b.add_argument("--out", type=Path, help=f"where the site goes, default <repo>/{build.OUT}")
        if name == "serve":
            b.add_argument("--port", type=int, default=8000)
    t = sub.add_parser("todo", help=f"write {todo.FILE} from the milestones and the code's @todos")
    t.add_argument("repo", nargs="?", default=".", type=Path, help="the repo's root, holding scribe.toml")
    t.add_argument("--check", action="store_true", help="write nothing, exit 1 when it is out of date")
    x = sub.add_parser("context", help="print what a chat needs to code one module or milestone")
    x.add_argument("module", help="the module's name, or the repo's for the root")
    x.add_argument("milestone", nargs="?", help="as m2 or in full")
    x.add_argument("--repo", default=".", type=Path, help="the repo's root, holding scribe.toml")
    sub.add_parser("hook", help="run by the Claude Code plugin after an edit")
    return p


def _refused(findings: list) -> int:
    for f in findings:
        print(f, file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command == "hook":
        code, message = hook.hook(sys.stdin.read())
        sys.stderr.write(message)
        return code
    root = args.repo.resolve()
    if args.command == "todo":
        findings, text = todo.todo(root)
        if findings:
            return _refused(findings)
        file = root / todo.FILE
        same = file.is_file() and file.read_text() == text
        if args.check and not same:
            print(f"{todo.FILE} is out of date, run scribe todo", file=sys.stderr)
            return 1
        if not same:
            file.write_text(text)
        return 0
    if args.command == "context":
        try:
            findings, text = context.context(root, args.module, args.milestone)
        except context.ContextError as e:
            print(e, file=sys.stderr)
            return 1
        if findings:
            return _refused(findings)
        sys.stdout.write(text)
        return 0
    if args.command == "check":
        findings = check(root)
        for f in findings:
            print(f)
        return 1 if findings else 0
    out = (args.out or root / build.OUT).resolve()
    if args.command == "serve":
        build.serve(root, out, args.port)
        return 0
    try:
        findings = build.build(root, out)
    except build.BuildError as e:
        print(e)
        return 1
    for f in findings:
        print(f)
    return 1 if findings else 0
