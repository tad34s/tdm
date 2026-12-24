from pathlib import Path

from tdm.tests.utils import Tdm, assert_no_crash

# NOTE:
# rejoining a child of a forked dir - should be disabled
# what about symlinked? - should work the same


def test_rejoin_file(home: Path, adopted_repo: Path, tdm: Tdm):
    # fork
    """Rejoining a forked file on linux-dev points it back to the base version, and the file can be forked again afterwards."""
    tdm("use", "linux-dev")
    tdm("fork", ".bashrc")
    (home / ".bashrc").write_text("echo Different text")
    tdm("use", "base")
    tdm("use", "linux-dev", "-b")
    assert (home / ".bashrc").read_text() == "echo Different text"

    assert "linux-dev" in str((home / ".bashrc").readlink())
    # rejoin
    tdm.ok("rejoin", ".bashrc")

    # rejoin worked
    assert "linux-dev" not in str((home / ".bashrc").readlink())
    assert "files" in str((home / ".bashrc").readlink())
    # correct content
    assert (home / ".bashrc").read_text() == "echo hello from bashrc"

    tdm("use", "base")

    assert (home / ".bashrc").read_text() == "echo hello from bashrc"

    # can fork again
    tdm("use", "linux-dev")
    tdm("fork", ".bashrc")
    (home / ".bashrc").write_text("echo Different text")
    assert (home / ".bashrc").read_text() == "echo Different text"
    tdm("use", "base")
    assert (home / ".bashrc").read_text() == "echo hello from bashrc"
    tdm("use", "linux-dev")
    assert (home / ".bashrc").read_text() == "echo Different text"


def test_rejoin_dir(home: Path, adopted_repo: Path, tdm: Tdm):
    # fork
    """Rejoining a forked dir on linux-dev points it back to the base version, and the dir can be forked again afterwards."""
    tdm("use", "linux-dev")
    tdm.ok("fork", ".config/nvim")
    (home / ".config/nvim/lua/user/remaps.lua").write_text("echo Different remaps")
    tdm.ok("use", "base")

    # Check if forked is working correctly
    assert (
        home / ".config/nvim/lua/user/remaps.lua"
    ).read_text() == 'My remaps: \n vim vim.g.mapleader = " "'
    tdm("use", "linux-dev")
    assert "linux-dev" in str((home / ".config" / "nvim" / "lua").readlink())

    tdm.ok("rejoin", ".config/nvim")

    assert not (adopted_repo / "files" / ".config/nvim").is_symlink()
    # correct content
    assert (
        home / ".config/nvim/lua/user/remaps.lua"
    ).read_text() == 'My remaps: \n vim vim.g.mapleader = " "'

    tdm("use", "linux-dev", "-b")

    assert (
        home / ".config/nvim/lua/user/remaps.lua"
    ).read_text() == 'My remaps: \n vim vim.g.mapleader = " "'

    # can fork again
    tdm.ok("use", "linux-dev")
    tdm.ok("fork", ".config/nvim")
    (home / ".config/nvim/lua/user/remaps.lua").write_text("echo Different remaps")
    tdm.ok("use", "base")
    assert (
        home / ".config/nvim/lua/user/remaps.lua"
    ).read_text() == 'My remaps: \n vim vim.g.mapleader = " "'


def test_rejoin_child(home: Path, adopted_repo: Path, tdm: Tdm):
    """Forking a child of a forked dir fails and leaves the forked content alone.

    Note: despite its name, this runs `fork`, not `rejoin`; test_rejoin_subdir_of_forked_dir_fails_cleanly covers rejoin."""
    tdm("use", "linux-dev")
    tdm.ok("fork", ".config/nvim")
    (home / ".config/nvim/lua/user/remaps.lua").write_text("echo Different remaps")

    # check that rejoins failed
    tdm.fail("fork", ".config/nvim/lua")
    assert (home / ".config/nvim/lua/user/remaps.lua").read_text() == "echo Different remaps"


def test_fork_rejoin_parents(home: Path, adopted_repo: Path, tdm: Tdm):
    """Forking lua, then its parent nvim, then rejoining nvim leaves no symlinks inside the base files after switching profiles."""
    tdm.ok("use", "linux-dev")

    tdm.ok("fork", ".config/nvim/lua")

    tdm.ok("fork", ".config/nvim", input="y\n")

    tdm.ok("rejoin", ".config/nvim")

    tdm.ok("use", "base")

    tdm.ok("use", "linux-dev")

    assert not (adopted_repo / "files" / ".config" / "nvim ").is_symlink()
    assert not (adopted_repo / "files" / ".config" / "nvim" / "lua").is_symlink()


def test_rejoin_keep(home: Path, adopted_repo: Path, tdm: Tdm):
    """Test rejoin with keep option"""
    # Setup fork
    tdm.ok("use", "linux-dev")

    tdm.ok("fork", ".bashrc")

    (home / ".bashrc").write_text("echo Forked text")

    # Rejoin with keep
    tdm.ok("rejoin", ".bashrc", "--keep")

    # Verify original file was replaced with forked version
    original_path = adopted_repo / "files" / ".bashrc"
    assert original_path.read_text() == "echo Forked text"


def test_rejoin_non_forked_resource(home, adopted_repo, tdm: Tdm):
    """Test rejoining a resource that wasn't forked"""
    result = tdm.fail("rejoin", ".bashrc")
    assert "Resource was not forked" in result.output


def test_rejoin_keep_dir_replaces_base(home: Path, adopted_repo: Path, tdm: Tdm):
    """`rejoin --keep` on a forked dir should replace the base dir with the fork's contents.

    Bug: fs.move onto the existing base dir nests the fork inside it
    (files/.config/polybar/polybar) and the base keeps its old content.
    """
    tdm.ok("use", "linux-dev")
    tdm.ok("fork", ".config/polybar")
    (adopted_repo / "forks/linux-dev/.config/polybar/config.ini").write_text("forked polybar")
    tdm.ok("rejoin", ".config/polybar", "--keep")
    base = adopted_repo / "files/.config/polybar"
    assert (base / "config.ini").read_text() == "forked polybar"
    assert not (base / "polybar").exists()


def test_rejoin_dir_forked_only_through_child(home: Path, adopted_repo: Path, tdm: Tdm):
    """Rejoining a dir whose only fork is a child file should drop that fork.

    Bug: the dir is not in .forked_dirs, so `remove_forked_dir` asserts -> AssertionError.
    """
    tdm.ok("use", "linux-dev")
    tdm.ok("fork", ".config/nvim/lua/user/remaps.lua")
    tdm.ok("rejoin", ".config/nvim")
    assert not (adopted_repo / "forks/linux-dev/.config/nvim").exists()


def test_rejoin_subdir_of_forked_dir_fails_cleanly(home: Path, adopted_repo: Path, tdm: Tdm):
    """Rejoining a child of a forked dir should be refused with an error (see NOTE above).

    Bug: the child exists in the fork copy, so rejoin calls `remove_forked_dir(child)`,
    whose assert fails -> AssertionError instead of a clean error.
    """
    tdm.ok("use", "linux-dev")
    tdm.ok("fork", ".config/nvim")
    result = tdm.fail("rejoin", ".config/nvim/lua")
    assert_no_crash(result)
