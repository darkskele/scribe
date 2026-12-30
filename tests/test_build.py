import os
import shutil
from pathlib import Path

import pytest

from scribe import build
from scribe.cli import main

FIXTURE = Path(__file__).parent / "fixtures" / "cds"


@pytest.fixture
def repo(tmp_path):
    shutil.copytree(FIXTURE, tmp_path / "cds")
    return tmp_path / "cds"


@pytest.fixture
def site(repo):
    out = repo / build.OUT
    assert build.build(repo, out) == []
    return out


def page(out, path):
    return (out / path).read_text()


def files(out):
    return {p.relative_to(out).as_posix(): p.read_bytes() for p in sorted(out.rglob("*")) if p.is_file()}


# The site.


def test_builds_a_page_per_module(site):
    assert (site / "index.html").is_file()
    assert (site / "queue/index.html").is_file()


def test_decisions_are_left_out(site):
    assert not (site / "queue/decisions.html").exists()
    assert "Cursors and ready flags sit on their own cache line" not in page(site, "queue/index.html")


def test_same_docs_build_the_same_site_wherever_they_are(repo, tmp_path):
    other = tmp_path / "elsewhere" / "cds"
    shutil.copytree(FIXTURE, other)
    assert build.build(repo, tmp_path / "a") == []
    assert build.build(other, tmp_path / "b") == []
    assert files(tmp_path / "a") == files(tmp_path / "b")


def test_nothing_time_dependent_is_written(site):
    assert not (site / "needs.json").exists()
    assert not (site / "schema_violations.json").exists()
    assert not (site / build.BUILDINFO).exists()


def test_navigation_is_generated_from_the_tree(site):
    assert 'href="queue/index.html"' in page(site, "index.html")


def test_root_lists_its_parts(site):
    assert "<h2>Parts" in page(site, "index.html")


def test_work_list_puts_underway_first(site):
    root = page(site, "index.html")
    work = root[root.find('id="work"'):]
    assert work.find("cds-queue-m2") < work.find("cds-queue-m3") < work.find("cds-queue-m4") < work.find("cds-queue-m6")
    assert "cds-queue-m1" not in work[: work.find("</table>")]


def test_work_list_links_each_milestone(site):
    assert 'href="queue/index.html#cds-queue-m2"' in page(site, "index.html")


def test_milestones_expand_to_their_requirements_and_claims(site):
    queue = page(site, "queue/index.html")
    card = queue[queue.index('<details class="scribe-card scribe-card-done">'):]
    card = card[: card.index("</details>")]
    assert "2 of 2 done" in card
    assert 'id="cds-queue-r1"' in card and 'id="cds-queue-r2"' in card


def test_only_underway_milestones_start_open(site):
    queue = page(site, "queue/index.html")
    assert queue.count('<details class="scribe-card scribe-card-underway" open>') == 1
    assert queue.count("<details class=\"scribe-card") == 5
    assert queue.count(" open>") == 1


def test_a_refined_claim_links_to_the_one_it_refines(site):
    assert 'href="../index.html#cds-c1"' in page(site, "queue/index.html")
    assert 'id="cds-c1"' in page(site, "index.html")


def test_parts_carry_their_brief_and_progress(site):
    root = page(site, "index.html")
    parts = root[root.index('id="parts"'):]
    assert "Bounded lock-free queues, one per shape" in parts
    assert "1 of 5 done" in parts


def test_each_page_shows_its_kind(site):
    assert '<p class="scribe-kind">area</p>' in page(site, "queue/index.html")


def test_variation_links_its_concept_and_concept_lists_variations(repo):
    edit = repo / "docs/queue/index.md"
    edit.write_text(edit.read_text().replace("kind: area", "kind: concept", 1))
    (repo / "include/cds/queue/spsc").mkdir()
    (repo / "docs/queue/spsc").mkdir()
    (repo / "docs/queue/spsc/index.md").write_text("---\nkind: variation\n---\n\n# spsc\n\nOne producer.\n")
    out = repo / build.OUT
    assert build.build(repo, out) == []
    assert 'variation of <a class="reference internal" href="../index.html">' in page(out, "queue/spsc/index.html")
    assert "<h2>Variations" in page(out, "queue/index.html")


def test_stub_is_marked_not_yet_designed(repo):
    (repo / "include/cds/buffer").mkdir()
    (repo / "docs/buffer").mkdir()
    (repo / "docs/buffer/index.md").write_text("---\nkind: area\nstub: true\n---\n\n# buffer\n\nFixed buffers.\n")
    out = repo / build.OUT
    assert build.build(repo, out) == []
    assert '<p class="scribe-kind">area, not yet designed</p>' in page(out, "buffer/index.html")


# Refusals.


def test_refused_while_check_finds_anything_and_the_last_site_kept(repo, site):
    (repo / "scribe.toml").write_text((repo / "scribe.toml").read_text().replace("schema = 1", "schema = 2"))
    assert [str(f) for f in build.build(repo, site)] == ["scribe.toml: schema 2, this scribe checks schema 1"]
    assert (site / "index.html").is_file()


def test_will_not_clear_a_directory_it_did_not_build(repo, tmp_path):
    out = tmp_path / "mine"
    out.mkdir()
    (out / "keep.txt").write_text("mine")
    with pytest.raises(build.BuildError):
        build.build(repo, out)
    assert (out / "keep.txt").read_text() == "mine"


def test_a_page_removed_from_the_docs_leaves_the_site(repo, site):
    (repo / "include/cds/buffer").mkdir()
    (repo / "docs/buffer").mkdir()
    (repo / "docs/buffer/index.md").write_text("---\nkind: area\nstub: true\n---\n\n# buffer\n\nFixed buffers.\n")
    assert build.build(repo, site) == []
    assert (site / "buffer/index.html").is_file()
    shutil.rmtree(repo / "docs/buffer")
    (repo / "include/cds/buffer").rmdir()
    assert build.build(repo, site) == []
    assert not (site / "buffer/index.html").exists()


# serve's change detection.


def test_a_changed_doc_changes_the_sources(repo):
    before = build._sources(repo)
    f = repo / "docs/queue/index.md"
    f.write_text(f.read_text() + "\n")
    os.utime(f, ns=(1, 1))
    assert build._sources(repo) != before


# The command.


def test_build_command(repo, capsys):
    assert main(["build", str(repo)]) == 0
    assert (repo / build.OUT / "index.html").is_file()


def test_build_command_prints_what_refused_it(repo, capsys):
    (repo / "scribe.toml").unlink()
    assert main(["build", str(repo)]) == 1
    assert "scribe.toml: missing" in capsys.readouterr().out
