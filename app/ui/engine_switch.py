"""The speech-engine switch flow shared by Settings and the "Switch to GPU" banner."""

from __future__ import annotations

import os
import subprocess
from tkinter import messagebox

from app.core import engine, paths
from bootstrap import core as bootstrap_core

TITLE = "Speech engine"


def request_switch(parent, app, other: str) -> bool:
    """Confirm and start the switch to ``other``. True if setup was launched: the
    caller must then close the app, because setup waits for this process to exit.

    ``parent`` owns the dialogs; ``app`` is the main window (asked whether a job is running).
    """
    is_busy = getattr(app, "is_busy", None)
    if callable(is_busy) and is_busy():
        messagebox.showinfo(TITLE, engine.BUSY_TEXT, parent=parent)
        return False
    if not messagebox.askyesno(TITLE, engine.switch_confirm_text(other), parent=parent):
        return False
    home = paths.app_home()
    env = dict(os.environ, **{paths.HOME_ENV: str(home)})
    try:
        subprocess.Popen(  # noqa: S603 - fixed argv built from the install dir
            engine.switch_command(home, other, os.getpid()),
            env=env,
            creationflags=bootstrap_core.no_window_flags(),
        )
    except OSError as e:
        messagebox.showerror(TITLE, f"Could not start setup:\n{e}", parent=parent)
        return False
    return True
