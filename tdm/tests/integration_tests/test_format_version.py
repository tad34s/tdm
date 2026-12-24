"""The repo's format version, stored as a single integer in `.tdm/format_version`.

Repos are shared between machines through git, so tdm can meet a repo written by a newer
tdm. The number changes only when the repo's layout changes incompatibly, not on every
release. A repo without the stamp counts as format 1.
"""

from pathlib import Path

import pytest

from tdm.tests.utils import Tdm, assert_no_crash

NEWER_FORMAT = "999"


def stamp(repo: Path) -> Path:
    return repo / ".tdm" / "format_version"


def set_newer_format(repo: Path) -> None:
    stamp(repo).parent.mkdir(exist_ok=True)
    stamp(repo).write_text(NEWER_FORMAT + "\n")


def snapshot(root: Path) -> dict[Path, str]:
    """Every path under `root` with its link target or contents, without git's own files."""
    result = {}
    for path in root.rglob("*"):
        if ".git" in path.parts:
            continue
        if path.is_symlink():
            result[path] = f"-> {path.readlink()}"
        else:
            result[path] = "dir" if path.is_dir() else path.read_text()
    return result


def test_init_stamps_format_version(home: Path, tdm: Tdm):
    """A new repo is stamped with format 1."""
    tdm.ok("init", "myrepo")
    assert stamp(home / "myrepo").read_text().strip() == "1"


def test_commands_leave_stamp_alone(adopted_repo: Path, tdm: Tdm):
    """Ordinary use does not rewrite the stamp, which would cause noisy commits."""
    before = stamp(adopted_repo).read_text()
    tdm.ok("use", "linux-dev")
    tdm.ok("fork", ".bashrc")
    tdm.ok("add", ".gitconfig")
    tdm.ok("patch")
    assert stamp(adopted_repo).read_text() == before


def test_unstamped_repo_works(home: Path, adopted_repo: Path, tdm: Tdm):
    """Repos made before the stamp existed can still be deployed and changed."""
    tdm.ok("eject")
    stamp(adopted_repo).unlink(missing_ok=True)
    tdm.ok("deploy", str(adopted_repo))
    tdm.ok("rm", ".bashrc")
    assert not (home / ".bashrc").is_symlink()


def test_deploy_refuses_newer_format(home: Path, cloned_repo: Path, tdm: Tdm):
    """Deploying a repo in a newer format fails, explains why and changes nothing."""
    set_newer_format(cloned_repo)
    before = snapshot(home)
    result = tdm.fail("deploy", str(cloned_repo))
    assert_no_crash(result)
    assert NEWER_FORMAT in result.output
    assert "newer" in result.output
    assert snapshot(home) == before


@pytest.mark.parametrize(
    "command",
    [
        ("add", ".gitconfig"),
        ("rm", ".bashrc"),
        ("fork", ".config/picom.conf"),
        ("rejoin", ".bashrc"),
        ("use", "base"),
        ("patch",),
    ],
    ids=lambda command: command[0],
)
def test_newer_format_is_not_modified(
    home: Path, adopted_repo: Path, tdm: Tdm, command: tuple[str, ...]
):
    """When the deployed repo moves to a newer format (say, after a pull), commands that would change it refuse to."""
    tdm.ok("use", "linux-dev")
    tdm.ok("fork", ".bashrc")
    set_newer_format(adopted_repo)
    before = snapshot(home)
    result = tdm.fail(*command)
    assert_no_crash(result)
    assert NEWER_FORMAT in result.output
    assert "newer" in result.output
    assert snapshot(home) == before


def test_eject_works_with_newer_format(home: Path, adopted_repo: Path, tdm: Tdm):
    """`eject` works even on a newer format, so there is always a way out."""
    set_newer_format(adopted_repo)
    tdm.ok("eject")
    assert not (home / ".bashrc").is_symlink()
    assert (home / ".bashrc").read_text() == "echo hello from bashrc"
