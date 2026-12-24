from pathlib import Path

from tdm.fs_utils import move
from tdm.tests.data import HOME_FILES
from tdm.tests.utils import Tdm, check_files, file_tree, without


def test_forcefully_removing_and_adding(home: Path, adopted_repo: Path, tdm: Tdm):
    """Re-adding polybar after its symlink was replaced by the real dir (moved out of the repo) manages it again with unchanged contents."""
    file = adopted_repo / "files" / ".config/polybar"
    (home / ".config/polybar").unlink()
    move(file, home / ".config/polybar")

    tdm("patch")

    tdm.ok("add", ".config/polybar")
    check_files(HOME_FILES, home)


def test_add_already_managed_file(home, adopted_repo, tdm: Tdm):
    """Test adding a file that's already managed"""
    result = tdm.fail("add", ".bashrc")
    assert "Already managing selected resource" in result.output


def test_add_already_managed_directory(home, adopted_repo, tdm: Tdm):
    """Test adding a directory that's already managed"""
    result = tdm.fail("add", ".config/nvim")
    assert "Already managing selected resource" in result.output


def test_adding_child(home: Path, adopted_repo: Path, tdm: Tdm):
    """Test adding a child of managed dir"""
    result = tdm.fail("add", ".config/nvim/lua")
    assert "Already managing selected resource" in result.output


def test_add_parent(home: Path, adopted_repo: Path, tdm: Tdm):
    """Adding `.config` while its child nvim is already an added dir succeeds after confirmation and keeps every file's contents."""
    (home / ".config" / "nvim" / ".lazy-lock.json").unlink()

    print(file_tree(home))
    tdm.ok("add", ".config", input="y\n")

    check_files(without(HOME_FILES, ".config/nvim/.lazy-lock.json"), home)


def test_add_and_remove_parent(home: Path, adopted_repo: Path, tdm: Tdm):
    """Adding `.config` over the added child nvim drops nvim from added_dirs; `rm .config` then turns .config back into real files with their backed-up contents."""
    (home / ".config" / "nvim" / ".lazy-lock.json").unlink()

    new_contents = "new_contents\n"

    # this change should not change the backup
    (home / ".config" / "nvim" / "lua" / "user" / "opts.lua").write_text(new_contents)

    tdm.ok("add", ".config", input="y\n")

    files = without(HOME_FILES, ".config/nvim/.lazy-lock.json")

    # deleted the record of child being added
    assert "nvim" not in (home / "dotfiles" / ".tdm" / "added_dirs").read_text()

    tdm.ok("rm", ".config")
    assert not (home / ".config").is_symlink()
    check_files(files, home)


def test_add_ignored(home: Path, adopted_repo: Path, tdm: Tdm):
    """Adding an ignored file (.lazy-lock.json) fails, both inside a managed dir and after that dir was removed."""
    tdm.fail("add", ".config/nvim/.lazy-lock.json")

    tdm("rm", ".config/nvim/")

    tdm.fail("add", ".config/nvim/.lazy-lock.json")


def test_add_excluded(home: Path, adopted_repo: Path, tdm: Tdm):
    """On mac (which excludes picom.conf), re-adding the removed picom.conf asks first: declining fails, accepting stores it in the repo without symlinking it."""
    tdm.ok("use", "mac")

    tdm.ok("rm", ".config/picom.conf")
    assert not (adopted_repo / "files" / ".config/picom.conf").exists()

    tdm.fail("add", ".config/picom.conf", input="n\n")

    tdm.ok("add", ".config/picom.conf", input="y\n")

    assert not (home / ".config/picom.conf").is_symlink()
    assert (adopted_repo / "files" / ".config/picom.conf").exists()


def test_add_excluded_parent_of_added(home: Path, adopted_repo: Path, tdm: Tdm):
    """Adding a new dir on mac stores all its files in the repo but leaves the excluded picom.conf a real file while symlinking the rest."""
    (home / ".config" / "new_dir").mkdir()
    (home / ".config" / "new_dir" / "picom.conf").touch()
    (home / ".config" / "new_dir" / "dotfile").touch()
    print(file_tree(home))
    tdm.ok("use", "mac")

    tdm.ok("add", ".config/new_dir")

    assert (adopted_repo / "files" / ".config" / "new_dir" / "picom.conf").exists()
    assert not (home / ".config" / "new_dir" / "picom.conf").is_symlink()
    assert (home / ".config" / "new_dir" / "dotfile").is_symlink()
    assert (home / ".config" / "new_dir" / "picom.conf").exists()


def test_add_and_remove_parent_with_forks(home: Path, adopted_repo: Path, tdm: Tdm):
    """Adding `.config` while its child polybar is forked on linux-dev, then `rm -k .config`, leaves .config in place."""
    tdm("use", "linux-dev")

    tdm.ok("fork", ".config/polybar")

    tdm.ok("add", ".config", input="y\n")

    tdm.ok("rm", ".config", "-k")

    assert (home / ".config").exists()


def test_add_invalid_resource(home, tdm: Tdm):
    """Test adding non-existent resource"""
    result = tdm.fail("add", "/non/existent/file")
    assert "Resource does not exist" in result.output


def test_add_dir_when_only_prefix_sibling_is_added_dir(home: Path, adopted_repo: Path, tdm: Tdm):
    """Adding `.config/polybar-x` must not count as "already managed".

    Bug: `is_managed` uses `startswith` against the added dir `.config/polybar`.
    """
    d = home / ".config/polybar-x"
    d.mkdir()
    (d / "a").write_text("a")
    tdm.ok("add", str(d / "a"))
    tdm.ok("add", str(d))


def test_add_dir_does_not_drop_sibling_added_dirs(home: Path, adopted_repo: Path, tdm: Tdm):
    """Adding dir `.config/nv` must not unregister the added dir `.config/nvim`.

    Bug: `remove_children_in_added_dir` uses `startswith`, so `.config/nvim` is removed from
    added_dirs.
    """
    d = home / ".config/nv"
    d.mkdir()
    (d / "a").write_text("a")
    tdm.ok("add", str(d / "a"))
    tdm.ok("add", str(d))
    added = (adopted_repo / ".tdm" / "added_dirs").read_text().split()
    assert ".config/nvim" in added, added


def test_add_parent_does_not_overwrite_base_with_fork(home: Path, adopted_repo: Path, tdm: Tdm):
    """Adding a parent dir must not copy a forked file's content over the base file.

    Bug: copy_dir_to_repo only skips symlinks into files/, so the symlink into forks/ is
    followed and its content copied over the base version.
    """
    tdm.ok("use", "linux-dev")
    tdm.ok("fork", ".config/picom.conf")
    (adopted_repo / "forks/linux-dev/.config/picom.conf").write_text("forked")
    tdm.ok("add", ".config", input="y\n")
    assert (adopted_repo / "files/.config/picom.conf").read_text() == "# My picom config"
