from pathlib import Path

from tdm.tests.data import HOME_FILES
from tdm.tests.utils import Tdm, check_files

# NOTE: Rm
# - Will delete the dotfile in repo
# - For the symlink it can either:
#   - Repalce with backup --backup
#   - Replace with removed dotfile --keep
#   - Do nothing - default

# --> Ds
# - Will only desymlink
# - For the symlink it can either:
#   - Repalce with backup
#   - Replace with removed dotfile --keep
#   - Do nothing


def test_rm_keep(home: Path, adopted_repo, tdm: Tdm):
    """`rm -k` keeps the current content in home; plain `rm` restores the backup from before the file was added; `rm -d` deletes it from home and the repo."""
    file = home / ".bashrc"
    file.write_text("modified bash")

    # testing keep
    tdm.ok("rm", "-k", ".bashrc")
    assert "modified bash" in file.read_text()

    tdm.ok("add", ".bashrc")

    # testing backup
    file.write_text("another bash")
    tdm.ok("rm", ".bashrc")
    assert "modified bash" in file.read_text()

    tdm.ok("add", ".bashrc")

    # testing doing nothing on default
    tdm.ok("rm", "-d", ".bashrc")
    assert not (home / ".bashrc").exists()
    assert not (adopted_repo / "files" / ".bashrc").exists()


def test_rm_partially_symlinked(home, adopted_repo, tdm: Tdm):
    """`rm` of a dir that is only partly symlinked (it holds an ignored file) turns it back into real files; after re-adding it and removing the ignored file, patch symlinks it whole."""
    (home / ".config/polybar/.lazy-lock.json").touch()
    tdm.ok("patch")
    check_files(HOME_FILES, home)

    tdm.ok("rm", ".config/polybar")
    assert not (home / ".config/polybar/config.ini").is_symlink()
    check_files(HOME_FILES, home)

    tdm.ok("add", ".config/polybar")
    (home / ".config/polybar/.lazy-lock.json").unlink()
    tdm.ok("patch")
    assert (home / ".config/polybar").is_symlink()
    check_files(HOME_FILES, home)


def test_remove_removes_changes(home, adopted_repo, tdm: Tdm):
    """A file created inside a managed dir is gone after `rm` restores the backup, and does not come back on re-add."""
    (home / ".config/polybar/hi").touch()
    tdm.ok("patch")
    tdm.ok("rm", ".config/polybar")
    assert not (home / ".config/polybar/hi").exists()

    tdm.ok("add", ".config/polybar")

    assert not (home / ".config/polybar/hi").exists()


def test_rm_invalid_resource(home, adopted_repo, tdm: Tdm):
    """Test removing non-existent resource"""
    result = tdm.fail("rm", "-d", "/non/existent/file")
    assert "Path does not exist" in result.output


def test_rm_not_managed(home, adopted_repo, tdm: Tdm):
    """Test removing non-managed resource"""
    new_file = home / "hi"
    new_file.touch()
    result = tdm.fail("rm", "-d", "hi")
    assert "not managed" in result.output


def test_rm_subdir_of_added_dir(home: Path, adopted_repo: Path, tdm: Tdm):
    """`rm` of a subdirectory of an added dir should work like `rm` of a file in it.

    Bug: rm calls `remove_added_dir(subdir)`, which asserts the subdir is in added_dirs
    -> AssertionError.
    """
    tdm.ok("rm", ".config/nvim/lua")
    assert not (adopted_repo / "files/.config/nvim/lua").exists()


def test_rm_dir_forked_by_other_profile(home: Path, adopted_repo: Path, tdm: Tdm):
    """`rm DIR` on base should remove DIR and its forks even if another profile forked it.

    Bug: rm checks `is_forked` (any profile) but `remove_forked_dir` only looks at the
    current profile's .forked_dirs -> AssertionError.
    """
    tdm.ok("use", "linux-dev")
    tdm.ok("fork", ".config/polybar")
    tdm.ok("use", "base")
    tdm.ok("rm", ".config/polybar")
    assert not (adopted_repo / "files/.config/polybar").exists()
    assert not (adopted_repo / "forks/linux-dev/.config/polybar").exists()


def test_rm_without_forks_dir(home: Path, adopted_repo: Path, tdm: Tdm):
    """A repo without the forks/ dir should work; git drops empty dirs on clone.

    Bug: State.profile_fork_dirs iterates the missing forks/ -> FileNotFoundError.
    """
    (adopted_repo / "forks").rmdir()
    tdm.ok("rm", ".bashrc")


def test_rm_keep_does_not_touch_prefix_sibling(home: Path, adopted_repo: Path, tdm: Tdm):
    """`rm -k .config/nvim` must leave a managed `.config/nvim2/f` alone.

    Bug: SymlinkManager.get_children matches by substring, so nvim2/f is also un-managed:
    its symlink becomes a real file and the repo copy is moved out.
    """
    d = home / ".config/nvim2"
    d.mkdir()
    (d / "f").write_text("f")
    tdm.ok("add", str(d / "f"))
    assert (d / "f").is_symlink()
    tdm.ok("rm", "-k", ".config/nvim")
    assert (d / "f").is_symlink(), "nvim2/f was un-managed by `rm .config/nvim`"


# Present in `cloned_repo` but not in the fake home, so deploying it makes no backup.
NO_ORIGINAL = Path(".deep/nested/configs/prefs.toml")


def test_rm_without_backup_keeps_contents(home: Path, deployed_cloned_repo: Path, tdm: Tdm):
    """`rm` of a file that had no original leaves the repo's version in home.

    Bug: the repo copy is deleted and home keeps a broken symlink, so the content is lost.
    """
    contents = (deployed_cloned_repo / "files" / NO_ORIGINAL).read_text()
    tdm.ok("rm", str(NO_ORIGINAL))
    assert not (home / NO_ORIGINAL).is_symlink()
    assert (home / NO_ORIGINAL).read_text() == contents
    assert not (deployed_cloned_repo / "files" / NO_ORIGINAL).exists()


def test_rm_without_backup_uses_fork(home: Path, deployed_cloned_repo: Path, tdm: Tdm):
    """Without a backup, `rm` of a forked file leaves the active profile's version in home."""
    tdm.ok("use", "linux-dev")
    tdm.ok("fork", str(NO_ORIGINAL))
    fork = deployed_cloned_repo / "forks/linux-dev" / NO_ORIGINAL
    fork.write_text("forked")
    tdm.ok("rm", str(NO_ORIGINAL))
    assert not (home / NO_ORIGINAL).is_symlink()
    assert (home / NO_ORIGINAL).read_text() == "forked"
    assert not fork.exists()
    assert not (deployed_cloned_repo / "files" / NO_ORIGINAL).exists()
