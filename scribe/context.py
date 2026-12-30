"""`scribe context`: what a chat needs to code one module, or one milestone of it, and nothing else.

From the module, its page and its decisions. From each page above it, only the brief and what binds this
module. From the code, the files and `@todo`s that are the module's, listed for the chat to open.
"""

import re
from pathlib import Path

from scribe import schema
from scribe.check import Finding, Page, load
from scribe.config import Config
from scribe.sphinx_ext import module_name
from scribe.todo import ROOTS, SUFFIXES, code_todos, owner

OPEN = re.compile(r"^(?P<fence>`{3,}|:{3,})\{?(?P<name>[\w-]*)")
# What a page above sets on the modules below it.
BINDS = ("Claims", "Interface")


class ContextError(Exception):
    """No such module or milestone. The message lists what there is."""


def context(root: Path, module: str, milestone: str | None = None) -> tuple[list[Finding], str]:
    """The findings that refused it, or the bundle."""
    found, cfg, read = load(root)
    if found:
        return found, ""
    pages = {d.dir: d for d in read.docs.values() if d.file == schema.PAGE}
    names = {module_name(d, p.meta) or cfg.repo: p for d, p in pages.items()}
    if module not in names:
        raise ContextError(f"no module {module!r}, one of {', '.join(sorted(names))}")
    page = names[module]
    prefix = f"{cfg.repo}-" if page.root else f"{cfg.repo}-{module}-"
    here = [i for i, n in read.needs.items() if n["type"] == "milestone" and n["docname"] == page.docname]
    chosen = None
    if milestone:
        chosen = milestone if milestone.startswith(prefix) else prefix + milestone
        if chosen not in here:
            raise ContextError(f"no milestone {milestone!r} in {module}, one of {', '.join(sorted(here)) or 'none'}")

    out = [f"# Context: {chosen or module}", ""]
    if chosen:
        out += [f"Work on this milestone only: {read.needs[chosen]['title']}", ""]
    for above in _above(page, pages):
        text = _trim((root / above.path).read_text())
        parts = [_brief(text)] + [s for name, s in _sections(text) if name in _binds(above, page)]
        out += [f"<above path=\"{above.path}\">", *_joined(parts), "</above>", ""]
    text = _milestones(_trim((root / page.path).read_text()), chosen, prefix)
    out += [f"<module path=\"{page.path}\">", text, "</module>", ""]
    ledger = root / page.path.replace(f"{schema.PAGE}.md", f"{schema.LEDGER}.md")
    if ledger.is_file():
        out += [f"<decisions path=\"{ledger.relative_to(root).as_posix()}\">", ledger.read_text().strip(), "</decisions>", ""]
    out += ["<code>", *_code(root, cfg, page, set(pages)), "</code>"]
    return [], "\n".join(out) + "\n"


def _above(page: Page, pages: dict[str, Page]) -> list[Page]:
    """The pages above this one, the root first."""
    if page.root:
        return []
    parts = page.dir.split("/")
    return [pages["/".join(parts[:n])] for n in range(len(parts))]


def _binds(above: Page, page: Page) -> tuple:
    """A variation meets everything its concept asks. Any other module, the claims and the interface."""
    concept = page.meta.get("kind") == "variation" and page.dir.rpartition("/")[0] == above.dir
    return ("Variation points", "Interface", "Milestones") if concept else BINDS


def _joined(parts: list[str]) -> list[str]:
    return ["\n\n".join(p.strip() for p in parts if p.strip())]


def _trim(source: str) -> str:
    """The page without its front matter."""
    if source.startswith("---\n"):
        source = source[source.index("\n---", 3) + 4 :]
    return source.strip()


def _blocks(lines: list[str]) -> list[tuple[int, int, str]]:
    """Each outermost fenced block: first line, last line, the directive's name."""
    out, i = [], 0
    while i < len(lines):
        m = OPEN.match(lines[i])
        if not m:
            i += 1
            continue
        fence = m["fence"]
        close = re.compile(rf"^{fence[0]}{{{len(fence)},}}\s*$")
        end = next((j for j in range(i + 1, len(lines)) if close.match(lines[j])), len(lines) - 1)
        out.append((i, end, m["name"]))
        i = end + 1
    return out


def _sections(text: str) -> list[tuple[str, str]]:
    """The level-2 sections: heading and text, headings inside fenced blocks ignored."""
    lines = text.split("\n")
    fenced = {n for a, b, _ in _blocks(lines) for n in range(a, b + 1)}
    starts = [n for n, l in enumerate(lines) if l.startswith("## ") and n not in fenced]
    return [(lines[a][3:].strip(), "\n".join(lines[a:b])) for a, b in zip(starts, [*starts[1:], len(lines)])]


def _brief(text: str) -> str:
    sections = _sections(text)
    return text[: text.index(sections[0][1])] if sections else text


def _milestones(text: str, chosen: str | None, prefix: str) -> str:
    """The page with the milestones this work is not about cut to a line each: the finished, or all but the chosen."""
    lines = text.split("\n")
    for a, b, name in reversed(_blocks(lines)):
        if name != "milestone":
            continue
        block = "\n".join(lines[a : b + 1])
        id = re.search(r"^:id:\s*(\S+)", block, re.M)[1]
        status = re.search(r"^:status:\s*(\S+)", block, re.M)[1]
        if id == chosen or (not chosen and status in ("open", "underway")):
            continue
        title = re.sub(r"^[`:]{3,}\{milestone\}\s*", "", lines[a])
        end = b + 1
        if end < len(lines) and not lines[end].strip():
            end += 1
        lines[a:end] = [f"- {id}, {status}. {title}"]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _code(root: Path, cfg: Config, page: Page, dirs: set[str]) -> list[str]:
    files = sorted({
        p.relative_to(root)
        for base in {cfg.code, *ROOTS}
        for p in (root / base).rglob("*")
        if p.suffix in SUFFIXES and p.is_file() and owner(p.relative_to(root), cfg, dirs) == page.dir
    })
    out = ["Files:", *(f"- {f.as_posix()}" for f in files)] if files else ["No files yet."]
    todos = [f"- {path}:{line} {text}" for dir, path, line, text in code_todos(root, cfg, dirs) if dir == page.dir]
    return out + (["", "Todos in them:", *todos] if todos else [])
