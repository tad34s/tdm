import traceback
from dataclasses import dataclass
from pathlib import Path
from types import TracebackType

from click.testing import CliRunner, Result

from tdm.cli import cli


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
    # print(f"StdErr:\n{result.stderr}")
    print(f"Exception:{result.exception}")
    tracebakc_ig: TracebackType = result.exc_info[2]
    print("Traceback:")
    print(traceback.print_tb(tracebakc_ig))
    print("-------")
    if home:
        print(f"Tree after {command_name}: \n", file_tree(home))
    assert result.exit_code == 0, f"{command_name} failed\n"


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
    """Fail if the command died from an unhandled exception rather than a clean exit."""
    exc = result.exception
    assert exc is None or isinstance(exc, SystemExit), f"unhandled {type(exc).__name__}: {exc!r}"


class Tdm:
    """Runs tdm commands in-process: `tdm(...)` runs unchecked, `.ok` / `.fail` assert the exit code."""

    def __init__(self, home: Path) -> None:
        self.runner = CliRunner()
        self.home = home

    def __call__(self, *args: str, input: str | None = None) -> Result:
        return self.runner.invoke(cli, list(args), input=input)

    def ok(self, *args: str, input: str | None = None) -> Result:
        result = self(*args, input=input)
        assert_result(result, " ".join(args), self.home)
        return result

    def fail(self, *args: str, input: str | None = None) -> Result:
        result = self(*args, input=input)
        print(result.output)
        assert result.exit_code != 0, f"tdm {' '.join(args)} should have failed"
        return result
