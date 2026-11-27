"""Disabled standalone legacy self-update entry point.

No packages are opened, processes stopped, files replaced or apps restarted.
"""
from __future__ import annotations

import sys


class Failed(Exception):
    pass


def run_update(package, sha256, version, app_dir, state, start_mode, **kwargs) -> dict:
    return {"version": version, "from": "", "ok": False, "rolled_back": False,
            "problem": "Self-updates are disabled in this copy of JARVIS."}


def main(argv: list[str] | None = None) -> int:
    print("Self-updates are disabled in this copy of JARVIS.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
