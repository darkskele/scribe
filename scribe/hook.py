"""`scribe hook`: run by Claude Code after it edits a file. Tells Claude what `scribe check` refuses in a repo's docs."""

import json
from pathlib import Path

from scribe.check import DOCS, check
from scribe.config import FILE

# The exit code Claude Code hands back to Claude, with what was written to stderr.
TELL_CLAUDE = 2


def hook(event: str) -> tuple[int, str]:
    """The exit code and message for one event, Claude Code's JSON. Silent unless docs scribe owns were edited."""
    path = (json.loads(event).get("tool_input") or {}).get("file_path")
    if not path:
        return 0, ""
    path = Path(path)
    root = next((p for p in path.parents if (p / FILE).is_file()), None)
    if root is None or not (path == root / FILE or (root / DOCS) in path.parents):
        return 0, ""
    found = check(root)
    if not found:
        return 0, ""
    return TELL_CLAUDE, "scribe check refuses these docs:\n" + "\n".join(map(str, found)) + "\n"
