"""`scribe build` and `scribe serve`: the site, from the docs alone, refused while `scribe check` finds anything."""

import functools
import http.server
import io
import shutil
import tempfile
import threading
import time
from pathlib import Path

from sphinx.application import Sphinx
from sphinx.util.console import nocolor

from scribe import config, sphinx_config
from scribe.check import DOCS, Finding, _warnings, check

OUT = "build/site"
# Marks a directory as a site scribe built, so a rebuild may clear it and nothing else.
MARK = ".scribe-site"
# Sphinx's record of the configuration, which holds paths from the machine that built it.
BUILDINFO = ".buildinfo"


class BuildError(Exception):
    """The site was not built. The message says why."""


def build(root: Path, out: Path) -> list[Finding]:
    """Builds the site into `out`. Returns the findings that refused it, or Sphinx's warnings while writing."""
    found = check(root)
    if found:
        return found
    cfg = config.load(root)
    _clear(out)
    nocolor()
    warnings = io.StringIO()
    with tempfile.TemporaryDirectory() as tmp:
        app = Sphinx(
            str(root / DOCS),
            None,
            str(out),
            f"{tmp}/doctrees",
            "html",
            confoverrides=sphinx_config.config(cfg.repo, site=True),
            status=None,
            warning=warnings,
            freshenv=True,
        )
        app.build()
    (out / BUILDINFO).unlink(missing_ok=True)
    (out / MARK).write_text("")
    return sorted(set(_warnings(root, warnings.getvalue())))


def _clear(out: Path) -> None:
    if out.exists():
        if any(out.iterdir()) and not (out / MARK).exists():
            raise BuildError(f"{out} is not a site scribe built, so it is left as it is")
        shutil.rmtree(out)
    out.mkdir(parents=True)


def _sources(root: Path) -> tuple:
    """What a rebuild depends on: every file under docs/, scribe.toml and the code's directories."""
    files = [root / config.FILE, *sorted((root / DOCS).rglob("*"))]
    try:
        code = root / config.load(root).code
        files += sorted(p for p in code.rglob("*") if p.is_dir())
    except config.ConfigError:
        pass
    return tuple((str(p), p.stat().st_mtime_ns) for p in files if p.exists())


def serve(root: Path, out: Path, port: int, report=print) -> None:
    """Builds the site, serves it on localhost, and rebuilds it whenever the docs change."""

    def rebuild() -> None:
        try:
            found = build(root, out)
        except BuildError as e:
            report(str(e))
            return
        for f in found:
            report(str(f))
        report(f"built {out}" if not found else "not rebuilt, the last site is still served")

    out.mkdir(parents=True, exist_ok=True)
    rebuild()
    handler = functools.partial(_Quiet, directory=str(out))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    report(f"serving http://127.0.0.1:{port}/")
    seen = _sources(root)
    try:
        while True:
            time.sleep(0.5)
            now = _sources(root)
            if now != seen:
                seen = now
                rebuild()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass
