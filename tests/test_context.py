import io
import json
import shutil
from pathlib import Path

import pytest

from scribe.cli import main
from scribe.context import ContextError, context
from scribe.hook import hook

FIXTURE = Path(__file__).parent / "fixtures" / "cds"
QUEUE = "docs/queue/index.md"


@pytest.fixture
def repo(tmp_path):
    shutil.copytree(FIXTURE, tmp_path / "cds")
    return tmp_path / "cds"


def bundle(repo, *args):
    found, out = context(repo, *args)
    assert found == []
    return out


def event(path):
    return json.dumps({"tool_input": {"file_path": str(path)}})


# The bundle.


def test_a_milestone_is_whole_and_the_others_a_line(repo):
    out = bundle(repo, "queue", "m2")
    assert ":id: cds-queue-m2" in out and "c1  open  ^cds-c1  Push and pop" in out
    assert "- cds-queue-m3, open. Element storage touched at construction" in out
    assert "No page fault after construction" not in out


def test_a_milestone_by_its_full_id_is_the_same(repo):
    assert bundle(repo, "queue", "cds-queue-m2") == bundle(repo, "queue", "m2")


def test_without_a_milestone_only_the_finished_are_cut(repo):
    out = bundle(repo, "queue")
    assert "- cds-queue-m1, done." in out
    assert ":id: cds-queue-m3" in out


def test_decisions_and_the_claims_above_are_in_it(repo):
    out = bundle(repo, "queue", "m2")
    assert "Cursors and ready flags sit on their own cache line" in out
    assert "c1  open  No system call on a hot path" in out


def test_the_modules_files_and_todos_are_listed(repo):
    (repo / "tests/queue").mkdir(parents=True)
    (repo / "tests/queue/test_a.cpp").write_text("// @todo cover the wrap\n")
    out = bundle(repo, "queue")
    assert "- include/cds/queue/spsc_queue.hpp\n- tests/queue/test_a.cpp\n" in out
    assert "- tests/queue/test_a.cpp:1 cover the wrap" in out


def test_a_variation_gets_all_its_concept_asks_and_no_siblings(repo):
    page = repo / QUEUE
    page.write_text(page.read_text().replace("kind: area", "kind: concept", 1))
    for name in ("spsc", "mpsc"):
        (repo / f"include/cds/queue/{name}").mkdir()
        (repo / f"docs/queue/{name}").mkdir()
        (repo / f"docs/queue/{name}/index.md").write_text(f"---\nkind: variation\n---\n\n# {name}\n\nThe {name} brief.\n")
    out = bundle(repo, "spsc")
    assert "r1  done  A full push returns false" in out
    assert "The spsc brief." in out and "The mpsc brief." not in out


def test_the_root_is_the_repos_name(repo):
    assert '<module path="docs/index.md">' in bundle(repo, "cds")


def test_an_unknown_module_or_milestone_lists_what_there_is(repo):
    with pytest.raises(ContextError, match="one of cds, queue"):
        context(repo, "nope")
    with pytest.raises(ContextError, match="cds-queue-m1, cds-queue-m2"):
        context(repo, "queue", "m99")


def test_command(repo, capsys):
    assert main(["context", "queue", "m2", "--repo", str(repo)]) == 0
    assert capsys.readouterr().out == bundle(repo, "queue", "m2")
    assert main(["context", "nope", "--repo", str(repo)]) == 1


# The hook.


def test_hook_tells_claude_what_is_refused(repo, monkeypatch, capsys):
    page = repo / QUEUE
    page.write_text(page.read_text().replace("r2  done", "r2  wip"))
    monkeypatch.setattr("sys.stdin", io.StringIO(event(page)))
    assert main(["hook"]) == 2
    assert "state 'wip' is not one of" in capsys.readouterr().err


def test_hook_is_silent_on_good_docs(repo):
    assert hook(event(repo / QUEUE)) == (0, "")


def test_hook_ignores_code_and_other_repos(repo, tmp_path):
    (repo / QUEUE).write_text("broken")
    assert hook(event(repo / "include/cds/queue/spsc_queue.hpp")) == (0, "")
    assert hook(event(tmp_path / "elsewhere/docs/a.md")) == (0, "")
    assert hook("{}") == (0, "")
