"""Run a child process whose limit does not depend on how busy the host is."""

import subprocess

CPU_SECONDS = 60


def run_child(args, **kwargs) -> subprocess.CompletedProcess[str]:
    """``subprocess.run`` with captured text and a limit on the child's own CPU time.

    A wall-clock timeout also counts the time a loaded machine lets the child wait.
    ``ulimit -t`` ends a runaway child only for what it computed itself, and an empty
    standard input keeps it from waiting for one.
    """
    return subprocess.run(
        ["/bin/sh", "-c", f'ulimit -t {CPU_SECONDS} && exec "$@"', "sh", *map(str, args)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        **kwargs,
    )
