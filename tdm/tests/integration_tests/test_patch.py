import shutil
from pathlib import Path

from tdm.tests.data import HOME_FILES
from tdm.tests.utils import Tdm, check_files, file_tree, without

# NOTE: Patch
# Patch shoudl do all the following things
# - Add files that were added in an added directory
# - Remove ignored files that somehow ended up in a symlinked dir
# - Recalculate symlink structrure
#   - if some links were deleted, it will relink them


def test_patch(home: Path, adopted_repo: Path, tdm: Tdm):
    """Patch symlinks a new dir created inside an added dir."""
    new_dir = home / ".config" / "nvim" / "plugins"
    new_dir.mkdir()
    (new_dir / "floaterminal.lua").touch()
    tdm.ok("patch")
    print(file_tree(home))
    assert new_dir.is_symlink()


def test_patch_kickout_dir(home: Path, adopted_repo: Path, tdm: Tdm):
    """Patch copes with ignored paths that are directories (.lazy-lock.json as a dir), both in home and in the repo."""
    new_dir = home / ".config/polybar"
    (new_dir / ".lazy-lock.json").mkdir()
    (new_dir / ".lazy-lock.json" / "hi").touch()
    (new_dir / ".lazy-lock.json" / "hi2").touch()
    (new_dir / ".lazy-lock.json" / "hi3").mkdir()
    print(file_tree(home))
    tdm.ok("patch")

    # now kickout where the target is populated somehow
    # testng if it can kickout directories
    (home / ".config/nvim/.lazy-lock.json").unlink()
    (home / ".config/nvim/.lazy-lock.json").mkdir()
    (home / ".config/nvim/.lazy-lock.json/hi").touch()

    (adopted_repo / "files" / ".config/nvim/.lazy-lock.json").mkdir()
    (adopted_repo / "files" / ".config/nvim/.lazy-lock.json/hi").touch()

    tdm.ok("patch")


def test_patch_with_ignore(home: Path, adopted_repo: Path, tdm: Tdm):
    """A new dir containing an ignored file is not symlinked as a whole; its other files are symlinked one by one."""
    new_dir = home / ".config" / "nvim" / "plugins"
    new_dir.mkdir()
    (new_dir / "floaterminal.lua").touch()
    (new_dir / ".lazy-lock.json").touch()
    # should recalculate the symlink structure correctly
    tdm.ok("patch")
    print(file_tree(home))
    assert not (new_dir).is_symlink()
    assert (new_dir / "floaterminal.lua").is_symlink()


def test_patch_new_ignore(home: Path, adopted_repo: Path, tdm: Tdm):
    """When a file in a symlinked dir is renamed to an ignored name, patch replaces the dir symlink with per-file symlinks."""
    new_dir = home / ".config" / "nvim" / "plugins"
    new_dir.mkdir()
    (new_dir / "floaterminal.lua").touch()
    (new_dir / "other_file").touch()
    tdm("patch")

    assert (new_dir).is_symlink()
    # changin already added file to ignored files
    (new_dir / "other_file").rename(new_dir / ".lazy-lock.json")
    # should correctly recalculate the symlink structure
    tdm.ok("patch")
    assert not (new_dir).is_symlink()
    assert (new_dir / "floaterminal.lua").is_symlink()


def test_patch_relinking(home: Path, adopted_repo: Path, tdm: Tdm):
    """Patch recreates a deleted symlink (nvim/lua)."""
    dir = home / ".config/nvim/lua"
    dir.unlink()
    assert not dir.exists()
    tdm.ok("patch")
    check_files(HOME_FILES, home)


def test_patch_whole_dir_is_symlnked(home: Path, adopted_repo: Path, tdm: Tdm):
    """Once nvim's ignored file is gone, patch symlinks nvim as a whole; a second patch still succeeds."""
    ignored = home / ".config/nvim/.lazy-lock.json"
    ignored.unlink()
    assert not ignored.exists()
    tdm.ok("patch")
    check_files(without(HOME_FILES, ".config/nvim/.lazy-lock.json"), home)
    tdm.ok("patch")


def test_patch_relinking_with_ignored(home: Path, adopted_repo: Path, tdm: Tdm):
    # symlinking whole neovim
    """After nvim was symlinked whole and then replaced by a real copy with an ignored and a new file, patch succeeds again."""
    ignored = home / ".config/nvim/.lazy-lock.json"
    ignored.unlink()
    assert not ignored.exists()
    tdm.ok("patch")
    check_files(without(HOME_FILES, ".config/nvim/.lazy-lock.json"), home)
    tdm.ok("patch")

    # replacing symlink with actual files
    nv_dir = home / ".config/nvim"
    nv_dir_src = adopted_repo / "files" / ".config/nvim"
    nv_dir.unlink()
    shutil.copytree(nv_dir_src, nv_dir)

    # adding back ignore and patching
    ignored.touch()
    (nv_dir / "init.lua").touch()
    print(file_tree(home))

    tdm.ok("patch")
    print(file_tree(home))


def test_patch_removed_files_in_repo(home: Path, adopted_repo: Path, tdm: Tdm):
    """Test patching correctly clears symlinks that point to the repo but the dotfile is no longer there.
    This can happen for example when a different machine removes some dotfiles, and we pull these changes.
    """

    dotfile = adopted_repo / "files" / ".config/picom.conf"
    dotfile.unlink()

    tdm.ok("patch")

    # assert not (home / ".config/picom.conf").exists(follow_symlinks=False)


def test_patch_removed_files_in_repo_added_dir(home: Path, adopted_repo: Path, tdm: Tdm):
    """Test patching correctly clears symlinks that point to the repo but the dotfile is no longer there.
    This can happen for example when a different machine removes some dotfiles,
    and we pull these changes. Here we also check if it works correctly when
    the broken symlink is in a an added dir which is partially symlinked.
    """

    dotfile = adopted_repo / "files" / ".config/rofi/scripts/launcher"
    dotfile.unlink()

    tdm.ok("patch")

    assert not (home / ".config/rofi/scripts/launcher").exists(follow_symlinks=False)


def use_profile_excluding(repo: Path, tdm: Tdm, name: str) -> None:
    """Add a profile that excludes `name` to the config and switch to it."""
    config = repo / "config.toml"
    config.write_text(config.read_text() + f'\n[excluding]\nexclude = ["{name}"]\n')
    tdm.ok("use", "excluding")


def test_patch_does_not_collect_excluded_file(home: Path, adopted_repo: Path, tdm: Tdm):
    """A new excluded file inside an added dir stays in home and is not copied into the repo.

    Bug: patch only skips ignored files, so the excluded file could get committed and pushed.
    """
    use_profile_excluding(adopted_repo, tdm, "secret")
    secret = home / ".config/nvim/secret"
    secret.write_text("s3cret")
    tdm.ok("patch")
    assert not (adopted_repo / "files/.config/nvim/secret").exists()
    assert not secret.is_symlink()
    assert secret.read_text() == "s3cret"


def test_patch_does_not_collect_excluded_file_in_new_dir(home: Path, adopted_repo: Path, tdm: Tdm):
    """A new dir inside an added dir is collected without the excluded file in it.

    Bug: the new dir is copied into the repo as a whole, minus ignored files only.
    """
    use_profile_excluding(adopted_repo, tdm, "secret")
    new_dir = home / ".config/nvim/plugins"
    new_dir.mkdir()
    (new_dir / "secret").write_text("s3cret")
    (new_dir / "init.lua").write_text("init")
    tdm.ok("patch")
    assert (new_dir / "init.lua").is_symlink()
    assert not (adopted_repo / "files/.config/nvim/plugins/secret").exists()
    assert not (new_dir / "secret").is_symlink()
    assert (new_dir / "secret").read_text() == "s3cret"


def test_patch_does_not_bring_back_deleted_excluded_file(home: Path, adopted_repo: Path, tdm: Tdm):
    """An excluded file deleted from the repo stays deleted, and the copy in home is kept.

    Bug: patch copies the home version back into the repo.
    """
    use_profile_excluding(adopted_repo, tdm, "opts.lua")
    opts = Path(".config/nvim/lua/user/opts.lua")
    assert not (home / opts).is_symlink()
    (adopted_repo / "files" / opts).unlink()
    tdm.ok("patch")
    assert not (adopted_repo / "files" / opts).exists()
    assert (home / opts).read_text() == "My ops"
