from pathlib import Path

from tdm.tests.utils import Tdm


def test_status_repo_outside_home(home: Path, tdm: Tdm):
    """`status` should work for a repo outside $HOME.

    Bug: status.py prints `state.repo.relative_to(Path.home())` -> ValueError.
    """
    repo = home.parent / "elsewhere"
    tdm.ok("init", str(repo))
    tdm.ok("deploy", str(repo))
    tdm.ok("status")
