import tomllib
from pathlib import Path

from tdm.tests.utils import Tdm


def test_init_command(cloned_repo: Path) -> None:
    """Test repository initialization"""
    assert (cloned_repo / "files").is_dir()
    assert (cloned_repo / "forks").is_dir()
    assert (cloned_repo / "bin").is_dir()
    assert (cloned_repo / "config.toml").is_file()

    # Verify config content
    with (cloned_repo / "config.toml").open("rb") as f:
        config = tomllib.load(f)
    assert config["bootstrap"] == ""
    assert ".lazy-lock.json" in config["ignore"]


def test_init_command_replace(adopted_repo: Path, home: Path, tdm: Tdm) -> None:
    """Re-running init on an existing repo, after confirmation, forgets the added dirs."""
    assert (adopted_repo / ".tdm" / "added_dirs").exists()
    tdm.ok("init", "dotfiles", input="y\n")
    assert not (adopted_repo / ".tdm" / "added_dirs").exists()
