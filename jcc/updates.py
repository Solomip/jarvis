"""Self-updates are disabled independently of saved settings in this copy.

Status and release metadata helpers remain for existing callers. This module
does not access the network, download packages or launch an installer.
"""
from __future__ import annotations

import re
from pathlib import Path

from jcc.config import ROOT

# Retained for the separate release-signing tool.
PUBLIC_KEY = bytes.fromhex("73baf598220bd21828554600ce51239274b541c12ee843649a4d72af2f4c8d37")
API = "https://api.github.com"
DEFAULTS = {"mode": "off", "repo": "https://github.com/Vihan-2008/jarvis", "check_hours": 24}
MODES = ("off",)
MANIFEST, SIGNATURE = "jarvis-update.json", "jarvis-update.sig"
DISABLED_REASON = "Self-updates are disabled in this copy of JARVIS."
VERSION_SHAPE = re.compile(r"^v?(\d{1,4})\.(\d{1,4})\.(\d{1,6})$")


class UpdateError(ValueError):
    """An update operation that this copy does not permit."""


def version_tuple(text) -> tuple[int, int, int] | None:
    found = VERSION_SHAPE.match(str(text or "").strip())
    return tuple(int(part) for part in found.groups()) if found else None


def current_version(root: Path | None = None) -> str:
    root = root or ROOT
    try:
        text = (root / "VERSION").read_text("utf-8").strip()
        if version_tuple(text):
            return text
    except OSError:
        pass
    from jcc import __version__
    return __version__


def repo_name(text) -> str:
    text = str(text or "").strip().removesuffix("/").removesuffix(".git")
    text = text.removeprefix("https://github.com/")
    return text if re.fullmatch(r"[A-Za-z0-9_.-]{1,40}/[A-Za-z0-9_.-]{1,100}", text) else ""


def managed(root: Path | None = None) -> str:
    return "disabled in this copy"


def settings(cfg) -> dict:
    # Ignore both local.toml and update-settings.json.
    return {**DEFAULTS, "mode": "off"}


def status(cfg) -> dict:
    # Ignore stale state, including a previously downloaded package.
    return {"current": current_version(), "mode": "off", "managed": managed(),
            "disabled": True, "latest": "", "available": False, "signed": False, "ready": False,
            "problem": DISABLED_REASON, "notes": "", "page": "", "checked_at": 0,
            "result": {}, "installing": None, "downloading": False}


def set_mode(cfg, mode) -> dict:
    if mode != "off":
        raise UpdateError(DISABLED_REASON)
    return status(cfg)


def check(cfg, get=None, now=None) -> dict:
    return status(cfg)


def due(cfg, now=None) -> bool:
    return False


def ready(cfg) -> dict | None:
    return None


def install_at_start(cfg) -> bool:
    return False


def download(cfg) -> dict:
    raise UpdateError(DISABLED_REASON)


def start_install(cfg, start: str = "background", popen=None) -> dict:
    raise UpdateError(DISABLED_REASON)


def background(cfg, stop=None, pause: float = 1800.0, first: float = 180.0) -> None:
    return
