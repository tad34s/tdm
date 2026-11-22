import subprocess
import sys

import click

from tdm.print_to_user import error, print_git
from tdm.state import State


@click.command(
    context_settings=dict(
        ignore_unknown_options=True,  # allow any Git flags/options
        help_option_names=[],  # disable click's help to pass '--help' to Git
    )
)
@click.argument("git_args", nargs=-1, type=click.UNPROCESSED)
def git(git_args) -> None:
    """Execute git commands in the current doployed repository."""

    state = State.current()
    if not state:
        error("No tdm repo deployed.")
        return

    state.clean_ignored_from_repo(state.file_dir)

    try:
        cmd = ["git", "--no-pager", "-c", "color.ui=always", *git_args]

        result = subprocess.run(cmd, check=False, cwd=state.repo, capture_output=True)

        if result.stdout:
            std_out = result.stdout.decode(errors="replace")
            print_git(std_out)

        if result.stderr:
            err_out = result.stderr.decode(errors="replace")
            print_git(err_out, error=True)

    except Exception as e:
        error(f"Failed to execute git: {e}")
        return

    # Propagate git's exit code
    sys.exit(result.returncode)
