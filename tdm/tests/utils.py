import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]

# A command that waits for something the test did not provide should fail, not hang the suite.
COMMAND_TIMEOUT_SECONDS = 30


def tdm_bin() -> Path | None:
    """The executable named by $TDM_BIN, or None to test the Python sources in this checkout."""
    value = os.environ.get("TDM_BIN")
    if not value:
        return None
    path = Path(value).resolve()
    if not (path.is_file() and os.access(path, os.X_OK)):
        raise pytest.UsageError(f"TDM_BIN is not an executable file: {path}")
    return path


# Resolved at import because the tests change the cwd, which would break a relative $TDM_BIN.
TDM_BIN = tdm_bin()
TDM_COMMAND = [sys.executable, "-m", "tdm"] if TDM_BIN is None else [str(TDM_BIN)]


@dataclass(frozen=True)
class Result:
    exit_code: int
    stdout: str
    stderr: str

    @property
    def output(self) -> str:
        """Stdout followed by stderr; the order in which they were interleaved is lost."""
        return self.stdout + self.stderr


@dataclass(frozen=True)
class File:
    path: Path
    contents: str


def without(files: list[File], *paths: str) -> list[File]:
    """Return `files` minus the entries at `paths`; every path must be present."""
    drop = {Path(p) for p in paths}
    missing = drop - {file.path for file in files}
    assert not missing, f"Not in the file list: {missing}"
    return [file for file in files if file.path not in drop]


def file_tree(path: Path, prefix: str = "", old_indent="", indent="   ") -> str:
    """Generate a string representation of the directory tree"""
    output = []
    item_name = path.name
    if path.is_symlink():
        if path.readlink().exists():
            item_name = "\033[36m" + item_name + f" -> {path.readlink()}" + "\033[0m"
        else:
            item_name = "\x1b[31m" + item_name + f" -> {path.readlink()}" + "\033[0m"
    elif path.is_dir():
        item_name = "\033[34m" + item_name + "/" + "\033[0m"

    item_text = f"{old_indent}{prefix}{item_name}"
    output.append(item_text)

    if path.is_dir() and ".git" != path.name:
        children = sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name))
        count = len(children)
        for i, child in enumerate(children):
            is_last = i == count - 1
            if is_last:
                new_prefix = "└── "
                new_indent = indent + "   "
            else:
                new_prefix = "├── "
                new_indent = indent + "|  "

            child_output = file_tree(child, new_prefix, indent, new_indent)
            output.append(child_output)

    return "\n".join(output)


def assert_result(result: Result, command_name: str, home: Path | None = None):
    print(f"StdOut:\n{result.stdout}")
    print(f"StdErr:\n{result.stderr}")
    print("-------")
    if home:
        print(f"Tree after {command_name}: \n", file_tree(home))
    assert result.exit_code == 0, f"{command_name} failed with exit code {result.exit_code}\n"


def check_files(files: list[File], home: Path):
    for file in files:
        real_file = home / file.path
        assert real_file.exists(), f"{str(real_file)} does not exist"
        assert real_file.read_text() == file.contents


def check_symlinked(paths: list[Path]):
    for file in paths:
        assert file.is_symlink(), f"{str(file)} is not a symlink"


def check_not_symlinked(paths: list[Path]):
    for file in paths:
        assert not file.is_symlink(), f"{str(file)} is a symlink"


def assert_no_crash(result: Result) -> None:
    """Fail if the command crashed (Python traceback, Rust panic, signal) rather than exiting cleanly."""
    assert result.exit_code >= 0, f"killed by signal {-result.exit_code}"
    for marker in ("Traceback (most recent call last)", "panicked at"):
        assert marker not in result.stderr, f"crashed:\n{result.stderr}"


def bare_clone(repo: Path, dest: Path) -> str:
    """Commit everything in `repo`, clone it to the bare repo `dest` and return its file:// URL."""
    identity = ["-c", "user.name=Test", "-c", "user.email=test@example.com"]
    for cmd in (
        ["git", "add", "-A"],
        ["git", *identity, "commit", "-m", "x"],
        ["git", "clone", "--bare", str(repo), str(dest)],
    ):
        subprocess.run(cmd, cwd=repo, check=True, capture_output=True)
    return dest.as_uri()


class Tdm:
    """Runs tdm as a subprocess: `tdm(...)` runs unchecked, `.ok` / `.fail` assert the exit code."""

    def __init__(self, home: Path) -> None:
        self.home = home

    def __call__(self, *args: str, input: str = "") -> Result:
        env = dict(os.environ)
        if TDM_BIN is None:
            env["PYTHONPATH"] = str(PROJECT_ROOT)
        process = subprocess.run(
            [*TDM_COMMAND, *args],
            check=False,
            input=input,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=COMMAND_TIMEOUT_SECONDS,
        )
        return Result(process.returncode, process.stdout, process.stderr)

    def ok(self, *args: str, input: str = "") -> Result:
        result = self(*args, input=input)
        assert_result(result, " ".join(args), self.home)
        return result

    def fail(self, *args: str, input: str = "") -> Result:
        result = self(*args, input=input)
        print(result.output)
        assert result.exit_code != 0, f"tdm {' '.join(args)} should have failed"
        return result
