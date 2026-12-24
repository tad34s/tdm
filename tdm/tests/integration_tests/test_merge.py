import os
from pathlib import Path

from tdm.tests.utils import Tdm


def test_merge_defaults_to_base_profile(
    home: Path, adopted_repo: Path, tdm: Tdm, tmp_path: Path, monkeypatch
):
    """`merge FILE` without --profile should diff against the base profile in nvim.

    Bug: merge.py reads `state.BASE_PROFILE`, which State does not define -> AttributeError.
    """
    # Stub nvim so the test never opens a real editor.
    fake_bin = tmp_path / "fakebin"
    fake_bin.mkdir()
    nvim = fake_bin / "nvim"
    nvim.write_text("#!/bin/sh\ntouch ~/nvim_called\n")
    nvim.chmod(0o755)
    monkeypatch.setenv("PATH", f"{fake_bin}{os.pathsep}{os.environ['PATH']}")

    tdm.ok("use", "linux-dev")
    tdm.ok("merge", ".bashrc")
    assert (home / "nvim_called").exists()
