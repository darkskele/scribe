"""scribe's Sphinx extension: requirements and claims written one per line, and what the site generates.

```{claims}
c1  open      ^cds-c1  Push and pop make no system call on any path
c2  open               No page fault after construction
```

Each line is a short ID, a state, optionally `^` and the IDs it refines, then the text. The full ID
is the short one behind the page's prefix, `cds-queue-c1`. Each line becomes a hidden need, and the
block renders as one compact table.

Navigation is generated from the tree, so no page lists another. With `scribe_site` set, the build is
the site: each page gets its kind, its children and its milestones as cards, the root its work list, and
decisions are left out, being the agents'.
"""

import re
from pathlib import PurePosixPath

from docutils import nodes
from sphinx import addnodes
from sphinx.application import Sphinx
from sphinx.util import logging
from sphinx.util.docutils import SphinxDirective
from sphinx_needs.data import SphinxNeedsData
from sphinx_needs.nodes import Need
from sphinx_needs.api import InvalidNeedException, NeedItemSource, create_need

from scribe import schema

logger = logging.getLogger(__name__)

LINE = re.compile(r"(?P<id>\S+)\s+(?P<state>\S+)\s+(?:\^(?P<refines>\S+)\s+)?(?P<text>\S.*)")
# Unfinished work first, so what is in hand is finished before more is started.
WORK = ("underway", "open")


def module_name(dir: str, front_matter: dict) -> str:
    """A module's name: its front matter's `name`, else its directory's, "" for the root."""
    if dir == "":
        return ""
    return str(front_matter.get("name") or dir.rpartition("/")[2])


def id_prefix(repo: str, dir: str, front_matter: dict) -> str:
    """What every ID on the page starts with: `cds-queue-`, or `cds-` on the root."""
    name = module_name(dir, front_matter)
    return f"{repo}-{name}-" if name else f"{repo}-"


def page_dir(docname: str) -> str:
    """The module's directory a document belongs to, "" for the root."""
    return docname.rpartition("/")[0]


def page_of(dir: str) -> str:
    """The docname of a directory's page."""
    return f"{dir}/{schema.PAGE}" if dir else schema.PAGE


def _front_matter(document: nodes.document) -> dict:
    """The page's front matter, which MyST leaves as the document's first field list."""
    for child in document.children:
        if isinstance(child, nodes.field_list):
            return {f[0].astext(): f[1].astext() for f in child.children}
        if not isinstance(child, (nodes.target, nodes.comment)):
            break
    return {}


class Lines(SphinxDirective):
    has_content = True
    need_type = ""
    app: Sphinx

    def run(self) -> list[nodes.Node]:
        env = self.env
        docname = env.docname
        what = schema.TITLES[self.need_type]
        letter = schema.TYPES[self.need_type]
        prefix = id_prefix(env.config.project, page_dir(docname), _front_matter(self.state.document))
        made = env.__dict__.setdefault("scribe_lines", set())

        # The directive's line is its opening fence, and its content starts on the next.
        fence = self.get_source_info()[1]
        out: list[nodes.Node] = []
        rows = []
        for i, raw in enumerate(self.content):
            if not raw.strip():
                continue
            line = fence + 1 + self.content.offset(i)
            m = LINE.fullmatch(raw.strip())
            if not m:
                self._warn(f"a {what} line is: ID, state, ^refines if any, text", line)
                continue
            short = m["id"]
            if not re.fullmatch(rf"{letter}[1-9][0-9]*", short):
                self._warn(f"{what} {short!r} is not {letter}<n>", line)
                continue
            refines = m["refines"].split(",") if m["refines"] else []
            try:
                need, need_nodes = create_need(
                    self.app,
                    self.state,
                    NeedItemSource.on_page(docname, lineno=line),
                    self.need_type,
                    m["text"],
                    id=prefix + short,
                    fields={"status": m["state"], "hide": True},
                    links={"refines": refines},
                )
            except InvalidNeedException as e:
                self._warn(f"Need could not be created: {e.message}", line)
                continue
            made.add(need["id"])
            out += need_nodes
            text, _ = self.parse_inline(m["text"], lineno=line)
            rows.append((need["id"], m["state"], ", ".join(refines), text))
        if not rows:
            return out
        label = nodes.paragraph("", schema.TITLES[self.need_type].capitalize() + "s", classes=["scribe-label"])
        return out + [label, _table(rows)] if env.config.scribe_site else out + [_table(rows)]

    def _warn(self, message: str, line: int) -> None:
        logger.warning(message, location=(self.env.docname, line), type="scribe", subtype="line")


def inline(text: str) -> list[nodes.Node]:
    """A title's text, its `code` spans as literals."""
    parts = text.split("`")
    if len(parts) % 2 == 0:
        return [nodes.Text(text)]
    return [nodes.literal(text=t) if i % 2 else nodes.Text(t) for i, t in enumerate(parts) if t]


def _state(state: str) -> nodes.inline:
    return nodes.inline("", state, classes=["scribe-state", f"scribe-{state}"])


def _ref(id: str) -> nodes.literal:
    """An ID that links to where it is written, resolved once every page is read."""
    return nodes.literal(text=id, classes=["scribe-ref"])


def _table(rows: list[tuple[str, str, str, list[nodes.Node]]]) -> nodes.table:
    """State, ID, text with what it refines: one row per requirement or claim."""
    table = nodes.table(classes=["scribe-lines", "colwidths-auto"])
    group = nodes.tgroup(cols=3)
    table += group
    for width in (10, 16, 74):
        group += nodes.colspec(colwidth=width)
    body = nodes.tbody()
    group += body
    for id, state, refined, text in rows:
        row = nodes.row(ids=[id], classes=[f"scribe-row-{state}"])
        if refined:
            text = [*text, nodes.inline("", " refines ", classes=["scribe-refines"])]
            for i, target in enumerate(refined.split(", ")):
                text += [nodes.Text(", "), _ref(target)] if i else [_ref(target)]
        for cell in ([_state(state)], [nodes.literal(text=id)], text):
            row += nodes.entry("", nodes.paragraph("", "", *cell))
        body += row
    return table


def _children(found: set[str], dir: str) -> list[str]:
    """The pages of a directory's immediate subdirectories, sorted."""
    out = []
    for doc in found:
        if PurePosixPath(doc).name != schema.PAGE:
            continue
        sub = page_dir(doc)
        if sub and sub != dir and sub.rpartition("/")[0] == dir:
            out.append(doc)
    return sorted(out)


def _source_read(app: Sphinx, docname: str, source: list[str]) -> None:
    """Appends each page's navigation: its children, and for the check its decisions."""
    if PurePosixPath(docname).name != schema.PAGE:
        return
    dir = page_dir(docname)
    found = app.env.found_docs
    children = _children(found, dir)
    if app.config.scribe_site:
        if children:
            entries = "\n".join(f"/{c}" for c in children)
            source[0] += f"\n\n```{{toctree}}\n:hidden:\n\n{entries}\n```\n"
        return
    ledger = f"{dir}/{schema.LEDGER}" if dir else schema.LEDGER
    docs = children + ([ledger] if ledger in found else [])
    if docs:
        entries = "\n".join(f"/{d}" for d in docs)
        source[0] += f"\n\n```{{toctree}}\n:hidden:\n\n{entries}\n```\n"


class Work(nodes.General, nodes.Element):
    """Where the root's work list goes, filled once every page is read."""


class Parts(nodes.General, nodes.Element):
    """Where a page's children are listed, filled once every page is read."""


class Card(nodes.General, nodes.Element):
    """A milestone on the site: a line that expands to its text, requirements and claims."""


class CardLine(nodes.General, nodes.Element):
    """The line of a card that is always shown."""


def _visit_card(self, node: Card) -> None:
    # An anchor inside a closed card opens it, so the ID sits on the body.
    opened = " open" if node["state"] == "underway" else ""
    self.body.append(f'<details class="scribe-card scribe-card-{node["state"]}"{opened}>')


def _depart_card(self, node: Card) -> None:
    self.body.append("</div></details>")


def _visit_line(self, node: CardLine) -> None:
    self.body.append("<summary>")


def _depart_line(self, node: CardLine) -> None:
    self.body.append(f'</summary><div class="scribe-card-body" id="{node["anchor"]}">')


def _progress(states: list[str]) -> str:
    """How many are done, the dropped left out. "" when there is nothing to do."""
    live = [s for s in states if s != "dropped"]
    return f"{live.count('done')} of {len(live)} done" if live else ""


def _card(need: dict, node: Need) -> Card:
    states = [
        next(c for c in ("open", "underway", "done", "dropped") if f"scribe-row-{c}" in row["classes"])
        for row in node.findall(nodes.row)
        if any(c.startswith("scribe-row-") and c[11:] in schema.STATES for c in row["classes"])
    ]
    line = CardLine(anchor=need["id"])
    line += _state(need["status"])
    line += nodes.inline("", "", *inline(need["title"]), classes=["scribe-title"])
    line += nodes.inline("", _progress(states), classes=["scribe-progress"])
    line += nodes.literal(text=need["id"])
    card = Card(state=need["status"])
    card += line
    card += [c.deepcopy() for c in node.children]
    return card


def _doctree_read(app: Sphinx, doctree: nodes.document) -> None:
    """On the site: each page's kind, its milestones as cards, its children, and on the root the work list."""
    if not app.config.scribe_site:
        return
    env = app.env
    docname = env.docname
    if PurePosixPath(docname).name != schema.PAGE:
        return
    top = next((c for c in doctree.children if isinstance(c, nodes.section)), None)
    if top is None:
        return
    meta = env.metadata.get(docname, {})
    dir = page_dir(docname)

    needs = SphinxNeedsData(env).get_needs_mutable()
    for node in list(doctree.findall(Need)):
        need = needs[node["refid"] if "refid" in node else node["ids"][0]]
        if need["type"] == "milestone":
            node.replace_self(_card(need, node))
    # A repo-wide claim sits under its own heading, which says what it is.
    for section in top.children:
        if isinstance(section, nodes.section) and section[0].astext() == "Claims":
            for label in [c for c in section.children if "scribe-label" in getattr(c, "attributes", {}).get("classes", ())]:
                section.remove(label)

    brief = next((c for c in top.children if isinstance(c, nodes.paragraph)), None)
    env.__dict__.setdefault("scribe_briefs", {})[docname] = brief.deepcopy() if brief else None

    kind = nodes.paragraph(classes=["scribe-kind"])
    kind += nodes.Text(str(meta.get("kind", "")) if dir else "overview")
    if meta.get("kind") == "variation":
        kind += nodes.Text(" of ")
        ref = addnodes.pending_xref(
            "", refdomain="std", reftype="doc", reftarget=f"/{page_of(dir.rpartition('/')[0])}", refexplicit=False
        )
        ref += nodes.inline("", page_of(dir.rpartition("/")[0]))
        kind += ref
    if _stub(meta):
        kind += nodes.Text(", not yet designed")
    top.insert(1, kind)

    if _children(env.found_docs, dir):
        title = "Variations" if meta.get("kind") == "concept" else "Parts"
        parts = nodes.section("", nodes.title("", title), Parts(), ids=["parts"], names=["parts"])
        # Before the milestones, so a reader meets the parts with the design and the work comes last.
        at = next((i for i, c in enumerate(top.children)
                   if isinstance(c, nodes.section) and c[0].astext() == "Milestones"), len(top.children))
        top.insert(at, parts)
    if not dir:
        work = nodes.section("", nodes.title("", "Work"), Work(), ids=["work"], names=["work"])
        top.insert(top.index(brief) + 1 if brief else 2, work)


def _stub(meta: dict) -> bool:
    return meta.get("stub") in (True, "true", "True")


def _grid(css: str, widths: tuple, rows: list[tuple[str, list[list[nodes.Node]]]]) -> nodes.table:
    """A table with no head: each row its class and its cells."""
    table = nodes.table(classes=[css, "colwidths-auto"])
    group = nodes.tgroup(cols=len(widths))
    table += group
    for width in widths:
        group += nodes.colspec(colwidth=width)
    body = nodes.tbody()
    group += body
    for name, cells in rows:
        row = nodes.row(classes=[name] if name else [])
        for cell in cells:
            row += nodes.entry("", nodes.paragraph("", "", *cell))
        body += row
    return table


def _doctree_resolved(app: Sphinx, doctree: nodes.document, docname: str) -> None:
    if not app.config.scribe_site:
        return
    env = app.env
    needs = SphinxNeedsData(env).get_needs_view()

    def uri(doc: str) -> str:
        return app.builder.get_relative_uri(docname, doc)

    def name_of(dir: str) -> str:
        return module_name(dir, env.metadata.get(page_of(dir), {})) or env.config.project

    for ref in list(doctree.findall(nodes.literal)):
        if "scribe-ref" in ref["classes"] and ref.astext() in needs:
            to = needs[ref.astext()]
            ref.replace_self(nodes.reference("", "", nodes.literal(text=to["id"]), refuri=f"{uri(to['docname'])}#{to['id']}"))

    milestones = [n for n in needs.values() if n["type"] == "milestone"]
    for node in list(doctree.findall(Work)):
        rows = []
        for need in milestones:
            if need["status"] in WORK:
                dir = page_dir(need["docname"])
                rows.append(((WORK.index(need["status"]), dir, id_number(need["id"])), need, dir))
        rows.sort(key=lambda r: r[0])
        out: nodes.Node = _grid("scribe-work", (10, 14, 76), [
            (f"scribe-row-{need['status']}", [
                [_state(need["status"])],
                [nodes.reference("", name_of(dir), refuri=uri(need["docname"]))],
                [nodes.reference("", "", *inline(need["title"]), refuri=f"{uri(need['docname'])}#{need['id']}")],
            ])
            for _, need, dir in rows
        ]) if rows else nodes.paragraph("", "Nothing underway or open.")
        node.replace_self(out)

    for node in list(doctree.findall(Parts)):
        rows = []
        for child in _children(env.found_docs, page_dir(docname)):
            dir = page_dir(child)
            states = [n["status"] for n in milestones if (page_dir(n["docname"]) + "/").startswith(dir + "/")]
            progress = "not yet designed" if _stub(env.metadata.get(child, {})) else _progress(states)
            brief = env.scribe_briefs.get(child)
            rows.append(("", [
                [nodes.reference("", name_of(dir), refuri=uri(child))],
                [c.deepcopy() for c in brief.children] if brief else [],
                [nodes.inline("", progress, classes=["scribe-progress"])],
            ]))
        node.replace_self(_grid("scribe-parts", (16, 66, 18), rows))


def id_number(id: str) -> int:
    """The number an ID ends with, so m10 sorts after m9."""
    return int(re.search(r"(\d+)$", id).group(1))


def _stable_ids(app: Sphinx, doctree: nodes.document, docname: str) -> None:
    """sphinx-needs names each need's container by a random UUID. Renames it by its need, so the same docs
    build the same site byte for byte."""
    for container in doctree.findall(nodes.container):
        ids = container["ids"]
        if not (ids and ids[0].startswith("SNCB-")):
            continue
        inner = next((c["ids"][0] for c in container.findall(nodes.table) if c["ids"]), None)
        if inner:
            container["ids"] = [f"SNCB-{inner}"]


def setup(app: Sphinx) -> dict:
    app.add_config_value("scribe_site", False, "env", types=[bool])
    for directive, need_type in (("reqs", "req"), ("claims", "claim")):
        app.add_directive(directive, type(f"Lines_{need_type}", (Lines,), {"need_type": need_type, "app": app}))
    app.add_node(Work)
    app.add_node(Parts)
    app.add_node(Card, html=(_visit_card, _depart_card))
    app.add_node(CardLine, html=(_visit_line, _depart_line))
    app.connect("source-read", _source_read)
    # After Sphinx's own collectors, so the page's front matter is in env.metadata.
    app.connect("doctree-read", _doctree_read, priority=900)
    app.connect("doctree-resolved", _doctree_resolved)
    # After sphinx-needs has laid out its needs.
    app.connect("doctree-resolved", _stable_ids, priority=900)
    return {"parallel_read_safe": False, "parallel_write_safe": True}
