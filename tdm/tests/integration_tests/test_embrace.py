"""`tdm embrace [PATH]` deletes the backups of the original files, after asking.

The dotfiles stay managed and symlinked. From then on `eject` and `rm` have no original to
restore, so they leave the repo's version in home.
"""

from pathlib import Path

from tdm.tests.data import HOME_FILES
from tdm.tests.utils import Tdm, assert_no_crash, check_files, check_symlinked


def backed_up_files(home: Path) -> set[Path]:
    backups = home / ".local/share/tdm/original_files"
    return {path.relative_to(backups) for path in backups.rglob("*") if path.is_file()}


def test_embrace_deletes_backups_only(home: Path, adopted_repo: Path, tdm: Tdm):
    """All backups are gone, while the dotfiles stay symlinked with unchanged contents."""
    assert backed_up_files(home)
    tdm.ok("embrace", input="y\n")
    assert not backed_up_files(home)
    check_symlinked([home / ".bashrc", home / ".config/picom.conf", home / ".config/polybar"])
    check_files(HOME_FILES, home)


def test_embrace_asks_first(home: Path, adopted_repo: Path, tdm: Tdm):
    """Declining keeps every backup; they are the only copies of the original files."""
    before = backed_up_files(home)
    tdm.fail("embrace", input="n\n")
    assert backed_up_files(home) == before
    # The same command works when confirmed, so it was the answer that stopped it.
    tdm.ok("embrace", input="y\n")


def test_eject_after_embrace_leaves_repo_version(home: Path, adopted_repo: Path, tdm: Tdm):
    """`eject` after `embrace` puts copies of the dotfiles in home and leaves the repo intact."""
    (home / ".bashrc").write_text("edited")
    tdm.ok("embrace", input="y\n")
    tdm.ok("eject")
    assert not (home / ".bashrc").is_symlink()
    assert (home / ".bashrc").read_text() == "edited"
    assert (adopted_repo / "files/.bashrc").read_text() == "edited"
    assert not (home / ".config/polybar").is_symlink()
    assert (home / ".config/polybar/config.ini").read_text() == "# polybar config"


def test_embrace_single_file(home: Path, adopted_repo: Path, tdm: Tdm):
    """Embracing one file leaves the backups of the others, which `eject` still restores."""
    (home / ".bashrc").write_text("edited")
    (home / ".config/picom.conf").write_text("edited")
    before = backed_up_files(home)
    tdm.ok("embrace", ".bashrc", input="y\n")
    assert backed_up_files(home) == before - {Path(".bashrc")}
    tdm.ok("eject")
    assert (home / ".bashrc").read_text() == "edited"
    assert (home / ".config/picom.conf").read_text() == "# My picom config"


def test_rm_dir_after_embrace(home: Path, adopted_repo: Path, tdm: Tdm):
    """`rm` of an embraced dir leaves the repo's version in home and removes it from the repo."""
    (home / ".config/polybar/config.ini").write_text("edited")
    tdm.ok("embrace", ".config/polybar", input="y\n")
    tdm.ok("rm", ".config/polybar")
    assert not (home / ".config/polybar").is_symlink()
    assert (home / ".config/polybar/config.ini").read_text() == "edited"
    assert not (adopted_repo / "files/.config/polybar").exists()


def test_files_added_after_embrace_are_backed_up(home: Path, adopted_repo: Path, tdm: Tdm):
    """`embrace` applies to the backups that exist now; later additions get theirs as usual."""
    tdm.ok("embrace", input="y\n")
    (home / ".newrc").write_text("original")
    tdm.ok("add", ".newrc")
    (home / ".newrc").write_text("edited")
    tdm.ok("eject")
    assert (home / ".newrc").read_text() == "original"


def test_excluded_file_leaves_home_after_embrace(home: Path, adopted_repo: Path, tdm: Tdm):
    """Switching to a profile that excludes an embraced file removes it from home, not the repo."""
    tdm.ok("embrace", input="y\n")
    tdm.ok("use", "mac")
    assert not (home / ".config/picom.conf").exists(follow_symlinks=False)
    assert (adopted_repo / "files/.config/picom.conf").exists()


def test_embrace_unmanaged_path(home: Path, adopted_repo: Path, tdm: Tdm):
    """Embracing a path that tdm does not manage fails, names it and deletes nothing."""
    (home / "unmanaged.txt").write_text("x")
    before = backed_up_files(home)
    result = tdm.fail("embrace", "unmanaged.txt", input="y\n")
    assert_no_crash(result)
    assert "unmanaged.txt" in result.output
    assert backed_up_files(home) == before


def test_embrace_without_deployment(home: Path, tdm: Tdm):
    """`embrace` needs a deployed repo."""
    result = tdm.fail("embrace", input="y\n")
    assert "No tdm repo deployed" in result.output
