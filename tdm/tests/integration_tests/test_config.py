from pathlib import Path

from tdm.tests.data import HOME_FILES
from tdm.tests.utils import Tdm, check_files, check_not_symlinked, check_symlinked


def test_use_only(home: Path, adopted_repo: Path, tdm: Tdm):
    """The server profile's use-only deploys only the nvim and dev (bin) files; everything else stays unsymlinked with unchanged contents."""
    tdm.ok("use", "server")

    check_files(HOME_FILES, home)

    nvim_path = home / ".config" / "nvim" / "lua"
    check_symlinked([nvim_path])

    bin_path = home / "bin"
    check_symlinked([bin_path])

    paths_rest = [
        x.path for x in HOME_FILES if ("nvim" not in str(x.path) and "dev" not in str(x.path))
    ]
    check_not_symlinked(paths_rest)


def append_config(repo: Path, text: str) -> None:
    config = repo / "config.toml"
    config.write_text(config.read_text() + "\n" + text + "\n")


def test_include_of_non_excluded_path(home: Path, adopted_repo: Path, tdm: Tdm):
    """A profile `include` of a path that is not excluded should be a no-op.

    Bug: Config.load calls `exclude.remove(file)` -> ValueError.
    """
    append_config(adopted_repo, '[inc]\ninclude = ["not_excluded_anywhere"]')
    tdm.ok("use", "inc")


def test_use_only_matching_nothing_uses_nothing(home: Path, adopted_repo: Path, tdm: Tdm):
    """A profile whose use-only matches no file should deploy nothing.

    Bug: the resolved use_only list is empty, which `is_excluded` treats as "no use-only",
    so every file is deployed.
    """
    append_config(adopted_repo, '[empty]\nuse-only = ["zzz_no_such_file"]')
    tdm.ok("use", "empty")
    assert not (home / ".bashrc").is_symlink()


def test_profile_ignore(home: Path, adopted_repo: Path, tdm: Tdm):
    """A profile's `ignore` (documented in init's config template) should be honoured.

    Bug: Config.load never reads a profile's `ignore`, so polybar stays a whole-dir symlink.
    """
    append_config(adopted_repo, '[ign]\nignore = ["launch.sh"]')
    tdm.ok("use", "ign")
    assert not (home / ".config/polybar").is_symlink()


def test_ignore_matches_relative_path_only(home: Path, tdm: Tdm):
    """An `ignore` entry should match paths inside the repo/home, not the repo's own location.

    Bug: `is_ignored` and friends get absolute paths, so `ignore = ["dotfiles"]` matches every
    file under ~/dotfiles, and the next patch (here via `tdm git`) moves them out of the repo.
    """
    repo = home / "dotfiles"
    tdm.ok("init", str(repo))
    (repo / "config.toml").write_text('ignore = ["dotfiles"]\n')
    tdm.ok("deploy", str(repo))
    (home / ".conf").mkdir()
    (home / ".conf/a").write_text("a")
    tdm.ok("add", str(home / ".conf"))
    tdm("git", "status")
    assert (repo / "files/.conf/a").exists()
