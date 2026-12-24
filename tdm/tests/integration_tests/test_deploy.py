import shutil
import subprocess
from pathlib import Path
from unittest.mock import Mock

from git import Repo

from tdm.tests.data import HOME_FILES
from tdm.tests.utils import Tdm, check_files, check_symlinked


def test_deploy_command(deployed_cloned_repo: Path, home: Path) -> None:
    """Test deployment of a repo"""
    # Verify state files
    state_file = home / ".local" / "share" / "tdm" / "state"
    assert state_file.exists()


def test_deploy_command_forks(
    adopted_repo: Path,
    second_adopted_repo: Path,
    home: Path,
    tdm: Tdm,
) -> None:
    """Test deployment of a repo"""

    state_file = home / ".local" / "share" / "tdm" / "state"
    assert state_file.exists()

    tdm.ok("deploy", "dotfiles")
    check_files(HOME_FILES, home)

    tdm.ok("use", "linux-dev")

    tdm.ok("fork", ".config/polybar")
    check_files(HOME_FILES, home)

    symlinked: list[Path] = [
        home / x
        for x in [
            ".bashrc",
        ]
    ]
    check_symlinked(symlinked)

    tdm.ok("deploy", "teckafiles")
    check_files(HOME_FILES, home)

    # check_symlinked(symlinked)

    tdm.ok("vacate")

    tdm.ok("deploy", "dotfiles")
    check_files(HOME_FILES, home)

    check_symlinked(symlinked)

    tdm.ok("vacate")

    tdm.ok("deploy", "teckafiles")
    check_files(HOME_FILES, home)


def test_deploy_invalid_directory(home, tdm: Tdm):
    """Test deploy with non-existent directory"""
    result = tdm.fail("deploy", "/non/existent/path")
    assert "Directory provided does not exist" in result.output


def test_deploy_non_tdm_repo(home, tdm: Tdm):
    """Test deploy with directory that's not a TDM repo"""
    # Create a directory that's not a TDM repo
    non_repo = home / "not-a-repo"
    non_repo.mkdir()

    result = tdm.fail("deploy", str(non_repo))
    assert "Not a valid tdm repo" in result.output


def test_command_without_deployment(home, tdm: Tdm):
    """Test commands fail when no TDM is deployed"""
    commands = [
        ["add", ".bashrc"],
        ["rm", ".bashrc"],
        ["fork", ".bashrc"],
        ["rejoin", ".bashrc"],
        ["use", "new-profile"],
        ["vacate"],
    ]

    for cmd in commands:
        result = tdm.fail(*cmd)
        assert "No tdm repo deployed" in result.output


def test_bootstrap_on_deploy(home, cloned_repo, tdm: Tdm):
    """Test bootstrap script runs on deployment"""

    # Deploy with bootstrap
    tdm.ok("deploy", str(cloned_repo), "--bootstrap", "-p", "linux-dev")

    assert (home / "bootstrap_ran_linux").exists()


def test_bootstrap_failure_reported(home, cloned_repo, tdm: Tdm):
    """Test a failing bootstrap script is reported as such, not as an internal error"""

    failing_script = cloned_repo / "bin" / "mac.sh"
    failing_script.write_text("#!/bin/bash\necho 'bootstrap went wrong' >&2\nexit 1")
    failing_script.chmod(0o755)

    result = tdm.fail("deploy", str(cloned_repo), "--bootstrap", "-p", "mac")

    assert "Failed to execute bootstrap" in result.output
    assert "NoneType" not in result.output, (
        f"Internal error leaked into the message: {result.output}"
    )


def test_deploy_from_github_repo_already_exists(
    monkeypatch, second_adopted_repo: Path, home: Path, tdm: Tdm
) -> None:
    """Test deployment from a GitHub repository URL"""

    tdm("vacate")

    # Mock Repo.clone_from to copy our test repo instead of cloning
    def mock_clone_from(url: str, to_path: Path, depth=None):
        shutil.copytree(second_adopted_repo, to_path)
        return Mock(spec=Repo)

    monkeypatch.setattr(Repo, "clone_from", mock_clone_from)

    # Deploy using GitHub URL
    result = tdm.fail("deploy", "https://github.com/testuser/teckafiles.git")
    assert "exists" in result.output


def test_deploy_from_github_repo(
    monkeypatch, second_adopted_repo: Path, home: Path, tdm: Tdm
) -> None:
    """Test deployment from a GitHub repository URL"""

    tdm("vacate")

    # Mock Repo.clone_from to copy our test repo instead of cloning
    def mock_clone_from(url: str, to_path: Path, depth=None):
        shutil.copytree(second_adopted_repo, to_path)
        return Mock(spec=Repo)

    monkeypatch.setattr(Repo, "clone_from", mock_clone_from)

    # Deploy using GitHub URL
    tdm.ok("deploy", "https://github.com/testuser/teckafiles2.git")

    assert "teckafiles2" in (home / ".local" / "share" / "tdm" / "state").read_text()


def test_failed_deploy_keeps_previous_deployment(home: Path, adopted_repo: Path, tdm: Tdm):
    """A deploy that fails on an unknown profile must leave the current deployment intact.

    Bug: deploy desymlinks the current deployment before `State(...)` rejects the profile,
    so the links are gone while the state file still names the old repo.
    """
    other = home / "other"
    tdm.ok("init", str(other))
    tdm.fail("deploy", str(other), "--profile=nonexistent")
    assert (home / ".bashrc").is_symlink()
    assert (home / ".config/picom.conf").is_symlink()


def test_deploy_over_dangling_symlink(home: Path, cloned_repo: Path, tdm: Tdm):
    """A dangling symlink where a dotfile goes should be replaced on deploy.

    Bug: SymlinkNode.symlink checks `target_path.exists()`, which is False for a broken
    symlink, then `symlink_to` raises FileExistsError.
    """
    (home / ".bashrc").unlink()
    (home / ".bashrc").symlink_to(home / "gone")
    tdm.ok("deploy", str(cloned_repo))
    assert (home / ".bashrc").readlink() == cloned_repo / "files/.bashrc"


def test_first_deploy_without_app_data_dir(home: Path, tdm: Tdm):
    """Deploying a repo whose files collide with nothing in $HOME should work.

    Bug: nothing needs backing up, so ~/.local/share/tdm is never created, and
    State.update_symlinked_nodes `touch()`es a file in it -> FileNotFoundError.
    """
    repo = home / "dotfiles"
    tdm.ok("init", str(repo))
    (repo / "files/.brandnew").write_text("x")
    tdm.ok("deploy", str(repo))
    assert (home / ".brandnew").is_symlink()


def test_deploy_repo_without_files_dir(home: Path, tdm: Tdm):
    """Deploying a repo without the files/ dir should work; git drops empty dirs on clone.

    Bug: the symlink tree builder iterates the missing files/ -> FileNotFoundError.
    """
    repo = home / "dotfiles"
    tdm.ok("init", str(repo))
    (repo / "files").rmdir()
    tdm.ok("deploy", str(repo))


def test_deploy_with_failing_bootstrap_still_records_state(home: Path, cloned_repo: Path, tdm: Tdm):
    """If `deploy -b` links the files and then bootstrap fails, the deployment must be recorded.

    Bug: `state.save()` runs after `run_bootstrap()`, which exits on failure, so the links
    exist but `status`/`vacate` report that nothing is deployed.
    """
    (cloned_repo / "config.toml").write_text('bootstrap = "fail.sh"\n')
    script = cloned_repo / "bin/fail.sh"
    script.write_text("#!/bin/sh\nexit 1\n")
    script.chmod(0o755)
    tdm.fail("deploy", str(cloned_repo), "-b")
    assert (home / ".bashrc").is_symlink()
    tdm.ok("status")


def test_deploy_git_url_name_with_dots(
    home: Path, cloned_repo: Path, tdm: Tdm, tmp_path: Path, monkeypatch
):
    """Deploying `.../my.dots.git` should clone into a directory named `my.dots`.

    Bug: the name is taken as `split(".")[0]`, giving `my`.
    """
    for var in ("GIT_AUTHOR", "GIT_COMMITTER"):
        monkeypatch.setenv(f"{var}_NAME", "Test")
        monkeypatch.setenv(f"{var}_EMAIL", "test@example.com")
    subprocess.run(["git", "add", "-A"], cwd=cloned_repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "x"], cwd=cloned_repo, check=True, capture_output=True)
    bare = tmp_path / "my.dots.git"
    subprocess.run(
        ["git", "clone", "--bare", str(cloned_repo), str(bare)], check=True, capture_output=True
    )
    tdm.ok("deploy", str(bare))
    assert (home / "my.dots").exists(), f"cloned into: {[p.name for p in home.iterdir()]}"
