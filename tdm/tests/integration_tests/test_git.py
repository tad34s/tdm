from pathlib import Path

from tdm.tests.utils import Tdm


def test_git_without_deployment(tdm: Tdm, home: Path):
    """Test git command without deployed TDM repo"""
    tdm("vacate")
    result = tdm.fail("git", "status")
    assert "No tdm repo deployed" in result.output


# def test_git_command_in_repo(adopted_repo: Path, tdm: Tdm):
#     """Test git command executes in correct repository"""
#     result = tdm.ok("git", "rev-parse", "--show-toplevel")
#     assert str(adopted_repo) in result.output


def test_git_command_restores_state(adopted_repo: Path, tdm: Tdm, home: Path):
    """Test git command restores fork state after execution"""
    # Create and fork a file
    tdm("use", "linux-dev")
    tdm("fork", ".bashrc")

    # Verify initial symlink state
    file_path = home / ".bashrc"
    assert "linux-dev" in str(file_path.resolve())

    # Run git command
    tdm.ok("git", "status")

    # Verify symlink was restored
    assert "linux-dev" in str(file_path.resolve())


def test_git_sees_base_files(adopted_repo: Path, tdm: Tdm, home: Path, monkeypatch):
    """Test git command sees base files (not forks) during execution"""
    # The fake home has no git config, so commits need an identity from the environment.
    for var in ("GIT_AUTHOR", "GIT_COMMITTER"):
        monkeypatch.setenv(f"{var}_NAME", "Test")
        monkeypatch.setenv(f"{var}_EMAIL", "test@example.com")

    # Create base file and commit it
    bashrc = adopted_repo / "files" / ".bashrc"
    bashrc.write_text("base")
    tdm.ok("git", "add", ".")
    tdm.ok("git", "commit", "-m", "base file")

    # Fork and modify the file
    tdm.ok("use", "linux-dev")
    tdm.ok("fork", ".bashrc")
    fork_path = adopted_repo / "forks" / "linux-dev" / ".bashrc"
    fork_path.write_text("forked")

    # Modify backup (base) version
    backup_path = adopted_repo / "files" / ".bashrc"
    backup_path.write_text("modified base")

    # Check git sees the modified base version
    result = tdm("git", "status", "-s", "files/.bashrc")
    assert ".bashrc" in result.output


def test_git_command_failure_propagates(adopted_repo: Path, tdm: Tdm, home: Path):
    """Test git command failure propagates exit code"""
    # Invalid git command
    result = tdm.fail("git", "invalid-command")
    assert "invalid-command" in result.stderr


def test_git_command_with_flags(adopted_repo: Path, tdm: Tdm, home: Path):
    """Test git command handles flags and arguments"""
    # Create test file
    test_file = adopted_repo / "files" / "test.txt"
    test_file.write_text("test")

    result = tdm.ok("git", "add", "--verbose", "files/test.txt")
    assert "add 'files/test.txt'" in result.output
