"""Shared fixtures for the integration tests.

The tests only run the tdm executable and look at its exit code, output and the files
it leaves behind, so they work for any implementation. Set TDM_BIN to the path of the
executable to test; without it they run the Python sources in this checkout.

Every test runs in a fake home (`home`). Repo fixtures differ in how the repo came to be:

- cloned:  a ready-made repo whose files were written straight into it, as if
           cloned onto a new machine. Unrelated to the files in `home`.
- adopted: built from the files already in `home` with `tdm add`, so the files
           now live in the repo and `home` holds symlinks to them.

Repo fixtures are deployed unless their name or docstring says otherwise.
"""

from pathlib import Path

import pytest

from tdm.tests.data import HOME_FILES, SAMPLE_CONFIG
from tdm.tests.utils import Tdm, check_files, file_tree


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Fake $HOME, also the cwd, holding HOME_FILES. Nothing is managed by tdm yet."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    # These would point tdm or git at the real user's directories despite the fake $HOME.
    for var in ("XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.chdir(home)
    for file in HOME_FILES:
        new_file = home / file.path
        new_file.parent.mkdir(exist_ok=True, parents=True)
        with new_file.open("w") as f:
            f.write(file.contents)
    print("Starting home:")
    print(file_tree(home))
    return home


@pytest.fixture
def tdm(home: Path) -> Tdm:
    """Command runner for tests; see `Tdm`."""
    return Tdm(home)


@pytest.fixture
def cloned_repo(home: Path, tdm: Tdm) -> Path:
    """`~/dotfiles2`, a cloned repo. NOT deployed.

    Made with `init --git`, then files written straight into files/ (.bashrc,
    nvim remaps, myapp settings, a deeply nested prefs.toml) and bootstrap
    scripts into bin/ (bootstrap.sh, linux.sh).
    """
    repo = home / "dotfiles2"
    tdm.ok("init", "--git", str(repo), input="\n")
    (repo / "config.toml").write_text(SAMPLE_CONFIG)

    files_dir = repo / "files"

    bashrc = files_dir / ".bashrc"
    bashrc.write_text("# Sample bash config")

    nvim = files_dir / ".config" / "nvim"
    nvim.mkdir(parents=True)
    remaps = nvim / "lua/user/remaps.lua"
    remaps.parent.mkdir(parents=True)
    remaps.touch()

    config_dir = files_dir / ".config" / "myapp"
    config_dir.mkdir(parents=True)
    (config_dir / "settings.json").write_text('{"theme": "dark"}')

    deep_dir = files_dir / ".deep" / "nested" / "configs"
    deep_dir.mkdir(parents=True)
    (deep_dir / "prefs.toml").write_text("[ui]\nfont_size = 12")

    bin_dir = repo / "bin"
    bootstrap = bin_dir / "bootstrap.sh"
    bootstrap.write_text("#!/bin/bash\necho 'Bootstrapping...'")
    bootstrap.chmod(0o755)

    bootstrap_script = repo / "bin" / "linux.sh"
    bootstrap_script.write_text("#!/bin/bash\ntouch ~/bootstrap_ran_linux")
    bootstrap_script.chmod(0o755)

    return repo


@pytest.fixture
def deployed_cloned_repo(cloned_repo: Path, tdm: Tdm) -> Path:
    """`cloned_repo` deployed with the base profile."""
    tdm.ok("deploy", str(cloned_repo), "--profile=base")
    return cloned_repo


def adopt(home: Path, tdm: Tdm, name: str, paths: list[str]) -> Path:
    """Create `~/<name>`, deploy it, and `tdm add` each of `paths` from home."""
    repo = home / name
    tdm.ok("init", str(repo))
    (repo / "config.toml").write_text(SAMPLE_CONFIG)
    tdm.ok("deploy", str(repo))

    for path in paths:
        tdm.ok("add", str(home / path))

    print("\nAfter tdm use:")
    print(file_tree(home))

    assert (home / ".bashrc").is_symlink(), ".bashrc is not symlink"
    assert (home / ".config/picom.conf").is_symlink(), "picom.conf is not symlink"
    assert not (home / ".config/nvim").is_symlink(), "nvim is a symlink"
    check_files(HOME_FILES, home)
    return repo


@pytest.fixture
def adopted_repo(home: Path, tdm: Tdm) -> Path:
    """`~/dotfiles`, an adopted repo on the base profile. The main fixture for command tests.

    Adds nvim, polybar, picom.conf, rofi, bin/ and .bashrc. nvim is only partly
    symlinked because it contains the ignored .lazy-lock.json. bin/linux.sh is the
    linux-dev bootstrap script.
    """
    repo = adopt(
        home,
        tdm,
        "dotfiles",
        [
            ".config/nvim",
            ".config/polybar",
            ".config/picom.conf",
            ".config/rofi",
            "bin/",
            ".bashrc",
        ],
    )
    assert (home / ".config/polybar").is_symlink(), "polybar is not symlink"

    bootstrap_script = repo / "bin" / "linux.sh"
    bootstrap_script.write_text("#!/bin/bash\ntouch ~/bootstrap_ran_linux")
    bootstrap_script.chmod(0o755)
    return repo


@pytest.fixture
def second_adopted_repo(home: Path, tdm: Tdm) -> Path:
    """`~/teckafiles`, a second adopted repo with only nvim, picom.conf and .bashrc.

    Deploying it replaces the previous deployment, so a test requesting it after
    `adopted_repo` starts with this repo deployed.
    """
    return adopt(home, tdm, "teckafiles", [".config/nvim", ".config/picom.conf", ".bashrc"])
