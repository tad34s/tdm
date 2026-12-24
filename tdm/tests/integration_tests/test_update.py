import subprocess
from pathlib import Path

from tdm.tests.utils import Tdm


def test_update_reports_success(home: Path, adopted_repo: Path, tdm: Tdm, monkeypatch):
    """A successful `update` should print "dotfiles are up to date".

    Bug: update.py calls `sys.exit(result.returncode)` before `success(...)`, so the
    message is unreachable.
    """
    for var in ("GIT_AUTHOR", "GIT_COMMITTER"):
        monkeypatch.setenv(f"{var}_NAME", "Test")
        monkeypatch.setenv(f"{var}_EMAIL", "test@example.com")
    origin = home.parent / "origin.git"
    subprocess.run(["git", "init", "--bare", str(origin)], check=True, capture_output=True)
    tdm.ok("git", "add", "-A")
    tdm.ok("git", "commit", "-m", "init")
    tdm.ok("git", "remote", "add", "origin", str(origin))
    tdm.ok("git", "push", "-u", "origin", "HEAD")

    result = tdm.ok("update")
    # The full phrase, because git itself prints "Already up to date."
    assert "dotfiles are up to date" in result.output
