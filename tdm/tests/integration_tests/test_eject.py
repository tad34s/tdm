from dataclasses import replace
from pathlib import Path

from tdm.tests.data import HOME_FILES
from tdm.tests.utils import Tdm, check_files, file_tree, without


def test_eject(home: Path, adopted_repo: Path, tdm: Tdm):
    """`eject` on linux-dev restores the original home files from backup, dropping edits made through the symlinks."""
    tdm.ok("use", "linux-dev")

    (home / ".config/nvim/lua/user/remaps.lua").resolve().write_text("echo Different remaps")
    tdm.ok("eject")
    print(file_tree(home))
    check_files(HOME_FILES, home)


def test_eject_keep(home: Path, adopted_repo: Path, tdm: Tdm):
    """`eject -k` keeps the current contents in home and leaves the repo files (minus ignored and excluded ones) in place."""
    tdm.ok("use", "linux-dev")
    remaps = Path(".config/nvim/lua/user/remaps.lua")
    (home / remaps).resolve().write_text("echo Different remaps")
    tdm.ok("eject", "-k")
    files = [
        replace(file, contents="echo Different remaps") if file.path == remaps else file
        for file in HOME_FILES
    ]
    check_files(files, home)
    print(file_tree(adopted_repo))
    files = without(
        files, ".config/nvim/.lazy-lock.json", ".gitconfig", ".config/rofi/scripts/ignored_file"
    )
    check_files(files, adopted_repo / "files")


def test_eject_repo_outside_home(home: Path, tdm: Tdm):
    """`eject` should exit 0 for a repo outside $HOME.

    Bug: after ejecting, the success message does `state.repo.relative_to(Path.home())`
    -> ValueError, so the command exits nonzero.
    """
    repo = home.parent / "elsewhere"
    tdm.ok("init", str(repo))
    tdm.ok("deploy", str(repo))
    tdm.ok("eject")
