import shutil
from pathlib import Path

import pytest

from scribe.cli import main
from scribe.todo import todo

FIXTURE = Path(__file__).parent / "fixtures" / "cds"


@pytest.fixture
def repo(tmp_path):
    shutil.copytree(FIXTURE, tmp_path / "cds")
    return tmp_path / "cds"


def write(repo, path, text):
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(text)


def text(repo):
    found, out = todo(repo)
    assert found == []
    return out


def test_underway_comes_first_and_only_once(repo):
    out = text(repo)
    assert out.index("## Underway") < out.index("cds-queue-m2") < out.index("## [queue]") < out.index("cds-queue-m3")
    assert out.count("`cds-queue-m2`") == 1


def test_done_milestones_are_left_out(repo):
    assert "cds-queue-m1" not in text(repo)


def test_a_milestone_lists_its_requirements_and_claims(repo):
    assert "`cds-queue-m4`\n    - [ ] Every queue's orderings" in text(repo)


def test_a_done_claim_is_ticked_and_a_dropped_one_left_out(repo):
    page = repo / "docs/queue/index.md"
    page.write_text(page.read_text().replace("c3  open", "c3  done").replace("c4  open", "c4  dropped"))
    out = text(repo)
    assert "    - [x] Every queue's orderings" in out
    assert "cds-queue-c4" not in out


def test_code_todos_land_under_their_module(repo):
    write(repo, "include/cds/queue/a.hpp", "int a;\n// @todo cache the cursor\n")
    write(repo, "tests/queue/test_a.cpp", "/* @todo: cover the wrap */\n")
    write(repo, "tests/helpers.hpp", "// @todo split this\n")
    out = text(repo)
    root, queue = out[out.index("## [cds]") : out.index("## [queue]")], out[out.index("## [queue]") :]
    assert "- [`include/cds/queue/a.hpp:2`](include/cds/queue/a.hpp#L2) cache the cursor\n" in queue
    assert "(tests/queue/test_a.cpp#L1) cover the wrap\n" in queue
    assert "split this" in root


def test_a_stub_is_work(repo):
    write(repo, "include/cds/buffer/b.hpp", "")
    write(repo, "docs/buffer/index.md", "---\nkind: area\nstub: true\n---\n\n# buffer\n\nBuffers.\n")
    assert "## [buffer](docs/buffer/index.md)\n\n- [ ] Not yet designed\n" in text(repo)


def test_command_writes_then_checks(repo, capsys):
    assert main(["todo", "--check", str(repo)]) == 1
    assert main(["todo", str(repo)]) == 0
    assert (repo / "TODO.md").read_text() == text(repo)
    assert main(["todo", "--check", str(repo)]) == 0


def test_command_refuses_bad_docs_and_writes_nothing(repo, capsys):
    (repo / "scribe.toml").unlink()
    assert main(["todo", str(repo)]) == 1
    assert "scribe.toml: missing" in capsys.readouterr().err
    assert not (repo / "TODO.md").exists()


def test_a_stub_with_old_docs_points_at_them(repo):
    write(repo, "include/cds/buffer/b.hpp", "")
    write(repo, "docs/buffer/index.md", "---\nkind: area\nstub: true\n---\n\n# buffer\n\nBuffers.\n")
    write(repo, "docs/buffer/README.md", "# buffer\n")
    assert "- [ ] Not yet adopted, its milestones are in [README.md](docs/buffer/README.md)\n" in text(repo)
