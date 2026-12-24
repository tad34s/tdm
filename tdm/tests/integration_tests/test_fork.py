from pathlib import Path

from tdm.tests.utils import Tdm, file_tree

# NOTE: Fork
# Fork should work as follows:
# - Fork takes the current version of the file in the base profile and makes it a different file for the current profile
# - When the base profile is active you cannot fork
# - When forking:
#   - A child of a forked dir - does nothing (already forked) returns error
#   - A parent of a forked dir - warns that a the child is forked
#                              - forks the rest of the files
#                              - removes child from forked_dirs
# - If a --profile is passed, the fork will copy the file from profile specified instead, will ask if is ok to repalce the current fork if exists.
# - If the file specified is already forked it will do a warning and then simply replace the file
# - --symlink can be passes only when profile is specified. Instead of copying will create a symlink.
#   - Now the file is kept the same between the two profiles, but different from base.


def test_fork_file(home: Path, adopted_repo: Path, tdm: Tdm):
    """A forked file keeps its own content on linux-dev while base keeps the original; `use linux-dev -b` brings the forked version back."""
    tdm.ok("use", "linux-dev")

    tdm.ok("fork", ".bashrc")

    (home / ".bashrc").write_text("echo Different text")
    assert (home / ".bashrc").read_text() == "echo Different text"

    tdm.ok("use", "base")

    assert (home / ".bashrc").read_text() == "echo hello from bashrc"

    tdm.ok("use", "linux-dev", "-b")

    assert (home / ".bashrc").read_text() == "echo Different text"


def test_fork_dir(home: Path, adopted_repo: Path, tdm: Tdm):
    """A forked dir is linked from forks/linux-dev and keeps its own content on linux-dev while base keeps the original."""
    tdm.ok("use", "linux-dev")

    tdm.ok("fork", ".config/nvim")

    assert (home / ".config" / "nvim" / "lua").is_symlink()
    assert "linux-dev" in str((home / ".config" / "nvim" / "lua").readlink())

    (home / ".config/nvim/lua/user/remaps.lua").write_text("echo Different remaps")
    assert (home / ".config/nvim/lua/user/remaps.lua").read_text() == "echo Different remaps"

    tdm.ok("use", "base")

    assert (
        home / ".config/nvim/lua/user/remaps.lua"
    ).read_text() == 'My remaps: \n vim vim.g.mapleader = " "'

    tdm.ok("use", "linux-dev", "-b")

    assert (home / ".config/nvim/lua/user/remaps.lua").read_text() == "echo Different remaps"
    assert (home / ".config" / "nvim" / "lua").is_symlink()
    assert "linux-dev" in str((home / ".config" / "nvim" / "lua").readlink())


def test_fork_symlink(home: Path, adopted_repo: Path, tdm: Tdm):
    """Test fork with symlink option"""
    tdm.ok("use", "linux-dev")

    # First fork normally
    tdm.ok("fork", ".bashrc")

    tdm.ok("use", "mac")

    # Now fork with symlink to different profile
    tdm.ok("fork", ".bashrc", "--profile=linux-dev", "--symlink", input="y\n")

    # Verify symlink was created
    fork_path = adopted_repo / "forks" / "mac" / ".bashrc"
    assert fork_path.is_symlink()
    assert "linux-dev" in str(fork_path.readlink())


def test_fork_symlink_err(home: Path, adopted_repo: Path, tdm: Tdm):
    """Test fork with symlink option"""
    tdm.ok("use", "linux-dev")

    # First fork normally
    tdm.ok("fork", ".bashrc")

    print(file_tree(home))
    # Now fork with symlink to different profile
    result = tdm.fail("fork", ".bashrc", "--profile=mac", "--symlink", input="y\n")
    assert "The profile specified did not fork the selected path." in result.output

    tdm.fail("fork", ".bashrc", "--symlink")


def test_fork_non_existent_resource(home: Path, adopted_repo: Path, tdm: Tdm):
    """Test forking a non-existent resource"""
    result = tdm.fail("fork", "/non/existent/file")
    assert "Resource does not exist" in result.output


def test_forking_base(home: Path, adopted_repo: Path, tdm: Tdm):
    """Forking when inside the base profile shoud fail."""
    tdm("use", "base")
    result = tdm.fail("fork", ".config/nvim")
    assert "Error" in result.output


def test_forking_child(home: Path, adopted_repo: Path, tdm: Tdm):
    """Forking a child of a forked directory."""
    tdm("use", "linux-dev")
    tdm.ok("fork", ".config/nvim/lua/")

    # should fail
    result = tdm.fail("fork", ".config/nvim/lua/users")
    assert "Error" in result.output

    tdm("use", "base")

    (home / ".config/nvim/lua/user/remaps.lua").write_text("echo Different remaps")

    result = tdm.fail("fork", ".config/nvim/lua/users")
    assert "Error" in result.output

    tdm("use", "linux-dev")
    # warning, will just replace the fork
    # passing the profile variable means we are changing the content of a fork
    result = tdm.fail("fork", ".config/nvim", "--profile=base", input="y\nn\n")
    assert "Warning" in result.output

    # warning, will just replace the fork with a symlink to another fork
    result = tdm.ok("fork", ".config/nvim", "--profile=base", "--symlink", input="y\ny\n")
    assert "Warning" in result.output

    assert "echo Different remaps" in (home / ".config/nvim/lua/user/remaps.lua").read_text()

    print("------")
    print(file_tree(home))
    result = tdm.fail("fork", ".config/nvim/lua", "--profile=base", "-s", input="y\n")
    assert "Error" in result.output
    assert "Symlink" in result.output


def test_forking_parent(home: Path, adopted_repo: Path, tdm: Tdm):
    """Forking the parent of a forked dir asks first; accepting keeps the child's forked content and drops the child from .forked_dirs. Re-forking from base with --profile (copy, then --symlink) asks before overwriting and takes base's content."""
    tdm("use", "linux-dev")
    tdm.ok("fork", ".config/nvim/lua/user")

    (home / ".config/nvim/lua/user/remaps.lua").write_text("some remaps")

    result = tdm.fail("fork", ".config/nvim/lua", input="n\n")
    assert "Warning" in result.output

    tdm.ok("fork", ".config/nvim/lua", input="y\n")

    assert "some remaps" in (home / ".config/nvim/lua/user/remaps.lua").read_text()
    # Make sure the information about the child being forked is deleted
    assert (
        ".config/nvim/lua/user"
        not in (adopted_repo / "forks" / "linux-dev" / ".forked_dirs").read_text()
    )

    tdm("use", "base")

    (home / ".config/nvim/lua/user/remaps.lua").write_text("echo Different remaps")

    result = tdm.fail("fork", ".config/nvim/lua/users")
    assert "Error" in result.output

    tdm("use", "linux-dev")

    # warning, will just replace the fork
    # passing the profile variable means we are changing the content of a fork
    result = tdm.fail("fork", ".config/nvim", "--profile=base", input="n\n")
    assert "Warning" in result.output

    # warning, will just replace the fork with a symlink to another fork
    result = tdm.ok("fork", ".config/nvim", "--profile=base", input="y\ny\n")
    assert "Warning" in result.output

    assert "echo Different remaps" in (home / ".config/nvim/lua/user/remaps.lua").read_text()

    result = tdm.ok("fork", ".config/nvim", "--profile=base", "--symlink", input="y\ny\n")
    assert "Warning" in result.output
    assert (home / ".config/nvim/lua").is_symlink()


def test_fork_sibling_dirs(home: Path, adopted_repo: Path, tdm: Tdm):
    """Two sibling dirs (nvim, polybar) can both be forked on the same profile."""
    tdm("use", "linux-dev")
    tdm.ok("fork", ".config/nvim")

    tdm.ok("fork", ".config/polybar")


def test_forking_already_forked(home: Path, adopted_repo: Path, tdm: Tdm):
    """Forking an already forked dir fails; another profile can fork it separately; --profile equal to the current profile fails; --profile=linux-dev copies (or with --symlink links) linux-dev's fork after a warning."""
    tdm("use", "linux-dev")
    tdm.ok("fork", ".config/nvim")

    (home / ".config/nvim/lua/user/remaps.lua").write_text("echo Different remaps")

    # Already forked
    result = tdm.fail("fork", ".config/nvim")
    assert "Error" in result.output
    assert "echo Different remaps" in (home / ".config/nvim/lua/user/remaps.lua").read_text()

    tdm("use", "linux-dev-notebook")

    tdm.ok("fork", ".config/nvim")

    assert "echo Different remaps" not in (home / ".config/nvim/lua/user/remaps.lua").read_text()

    # Already forked
    result = tdm.fail("fork", ".config/nvim")
    assert "Error" in result.output

    # The profile specified is the current profile
    result = tdm.fail("fork", ".config/nvim", "--profile=linux-dev-notebook", input="y\n")
    assert "Error" in result.output

    # Will ask if you want to overwrite
    result = tdm.ok("fork", ".config/nvim", "--profile=linux-dev", input="y\n")
    assert "Warning" in result.output

    assert "echo Different remaps" in (home / ".config/nvim/lua/user/remaps.lua").read_text()

    # Will ask if you want to overwrite
    result = tdm.ok("fork", ".config/nvim", "--profile=linux-dev", "--symlink", input="y\n")
    assert "Warning" in result.output
    assert "linux-dev" in str((home / ".config" / "nvim" / "lua").resolve())

    assert "echo Different remaps" in (home / ".config/nvim/lua/user/remaps.lua").read_text()


def test_fork_parent_of_excluded_child(home: Path, adopted_repo: Path, tdm: Tdm):
    """On mac, forking polybar does not bring back the excluded picom.conf inside it."""
    (home / ".config" / "polybar" / "picom.conf").touch()
    tdm.ok("patch")

    tdm.ok("use", "mac")

    assert not (home / ".config" / "polybar" / "picom.conf").exists()

    tdm.ok("fork", ".config/polybar")

    assert not (home / ".config" / "polybar" / "picom.conf").exists()


def test_fork_dir_prefix_sibling_not_treated_as_forked(home: Path, adopted_repo: Path, tdm: Tdm):
    """With `.config/nvim` forked, adding an unrelated `.config/nvim2/f` must work.

    Bug: `is_forked_by_current_profile` uses `startswith`, so `.config/nvim2` counts as forked
    and the tree builder walks the missing forks/<profile>/.config/nvim2 -> FileNotFoundError.
    """
    tdm.ok("use", "linux-dev")
    tdm.ok("fork", ".config/nvim")
    d = home / ".config/nvim2"
    d.mkdir()
    (d / "f").write_text("f")
    tdm.ok("add", str(d / "f"))


def test_fork_copy_does_not_write_through_symlinked_fork(home: Path, adopted_repo: Path, tdm: Tdm):
    """Re-forking from a profile (copy) over a symlinked fork must not modify the other profile.

    Bug: the destination is a symlink to linux-dev's fork, and `copy2` writes through it,
    overwriting linux-dev's fork with the base content.
    """
    tdm.ok("use", "linux-dev")
    tdm.ok("fork", ".bashrc")
    (home / ".bashrc").write_text("linux-dev version")
    tdm.ok("use", "linux-dev-notebook")
    tdm.ok("fork", ".bashrc", "-p", "linux-dev", "--symlink")
    # Pass the repo path: a path through the symlinked ~/.bashrc resolves into the other fork.
    tdm.ok("fork", str(adopted_repo / "files/.bashrc"), "-p", "base", input="y\n")
    assert (adopted_repo / "forks/linux-dev/.bashrc").read_text() == "linux-dev version"
