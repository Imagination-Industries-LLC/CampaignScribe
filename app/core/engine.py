"""The installed app's speech engine (GPU or CPU profile): what is installed, when to
remind the user that an NVIDIA GPU is going unused, and how a switch is worded and started.

No Tk here; the dialogs live in ``app.ui.engine_switch``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.core import paths
from bootstrap import core as bootstrap_core

REMINDER_DISMISSED_KEY = "gpu_reminder_dismissed"
BUSY_TEXT = "Finish or cancel the running job before switching the speech engine."


def installed_profile() -> str | None:
    """The verified engine profile of an installed app ("gpu" or "cpu"), else None (dev, no state)."""
    if paths.mode() != "installed":
        return None
    state = bootstrap_core.read_state() or {}
    profile = state.get("profile")
    return profile if profile in bootstrap_core.PROFILES else None


def gpu_reminder_due(gpu: dict[str, Any], cfg: dict[str, Any]) -> bool:
    """True when the CPU engine is installed, an NVIDIA GPU is present but unused,
    and the user has not asked to stop being reminded.

    ``gpu`` is ``transcriber.check_gpu()``'s result: ``cpu_no_cuda`` means nvidia-smi
    found a GPU that this torch build cannot use.
    """
    if cfg.get(REMINDER_DISMISSED_KEY):
        return False
    if gpu.get("recommendation") != "cpu_no_cuda":
        return False
    return installed_profile() == "cpu"


def switch_confirm_text(other: str) -> str:
    """The confirmation shown before switching to the ``other`` profile."""
    size = bootstrap_core.human_size(bootstrap_core.download_bytes(other))
    if other == "cpu":
        return (
            "Transcription is several times slower on the CPU engine than on an NVIDIA GPU.\n\n"
            f"CampaignScribe will close and download the CPU speech engine (about {size}). "
            "You can switch back to GPU in Settings at any time. Continue?"
        )
    return (
        f"CampaignScribe will close and download the other speech engine (about {size}). Continue?"
    )


def switch_command(home: str | Path, other: str, pid: int) -> list[str]:
    """The launcher command that waits for this process to exit, then sets up ``other``."""
    home = Path(home)
    return [
        str(home / "python" / "pythonw.exe"),
        "-B",
        str(home / "bootstrap" / "launcher.py"),
        "--switch",
        other,
        "--wait-pid",
        str(pid),
    ]
