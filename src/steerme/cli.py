"""`steer`: SteerMe is being rebuilt phase by phase (see docs/roadmap/), so there are no commands yet."""

from __future__ import annotations

import argparse

from steerme import __version__


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="steer", description=__doc__)
    ap.add_argument("--version", action="version", version=__version__)
    ap.parse_args(argv)
    ap.print_help()
