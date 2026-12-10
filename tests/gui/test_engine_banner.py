"""The "Switch to GPU" reminder banner: shown for a CPU engine on a machine with an
unused NVIDIA GPU, with a one-click switch and a "Don't remind me" option."""

from __future__ import annotations

import os
import subprocess
import tkinter as tk
from tkinter import messagebox

import pytest

pytestmark = pytest.mark.gui

_NO_CUDA = {
    "recommendation": "cpu_no_cuda",
    "torch_version": "2.11.0+cpu",
    "torch_cuda_version": None,
    "smi_gpu_name": "NVIDIA GeForce RTX 4080",
}


def _make_app(monkeypatch, tmp_path, *, profile="cpu", mode="installed", gpu=None, dismissed=False):
    from app import config
    from app.core import engine

    monkeypatch.setattr("app.ui.app_window.check_gpu", lambda: dict(gpu or _NO_CUDA))
    monkeypatch.setattr(engine.paths, "mode", lambda: mode)
    monkeypatch.setattr(engine.paths, "app_home", lambda: tmp_path)
    state = {"profile": profile} if profile else None
    monkeypatch.setattr(engine.bootstrap_core, "read_state", lambda: state)
    if dismissed:
        cfg = config.load_config()
        cfg["gpu_reminder_dismissed"] = True
        config.save_config(cfg)
    from app.data import db

    db.init_db()
    try:
        from app.ui.app_window import AppWindow

        win = AppWindow()
    except tk.TclError as e:
        pytest.skip(f"No display: {e}")
    win.withdraw()
    win.update_idletasks()
    return win


@pytest.fixture
def make_app(monkeypatch, tmp_path):
    made = []

    def factory(**kw):
        win = _make_app(monkeypatch, tmp_path, **kw)
        made.append(win)
        return win

    yield factory
    for win in made:
        try:
            win.destroy()
        except tk.TclError:
            pass


def _shown(app) -> bool:
    return app.engine_banner.winfo_manager() == "pack"


def test_banner_shown_for_cpu_engine_with_unused_gpu(make_app):
    app = make_app()
    assert _shown(app)
    assert app.engine_banner_text.cget("text") == (
        "⚠  CPU engine: NVIDIA GeForce RTX 4080 is unused. Transcription is several times slower."
    )
    assert app.engine_banner_switch_btn.cget("text") == "Switch to GPU…"
    assert app.engine_banner_dismiss_btn.cget("text") == "Don't remind me"


def test_banner_hidden_for_gpu_engine(make_app):
    assert not _shown(make_app(profile="gpu"))


def test_banner_hidden_in_dev_mode(make_app):
    assert not _shown(make_app(mode="dev"))


def test_banner_hidden_without_nvidia_gpu(make_app):
    gpu = {"recommendation": "cpu_slow", "torch_version": "2.11.0+cpu", "smi_gpu_name": None}
    assert not _shown(make_app(gpu=gpu))


def test_banner_hidden_once_dismissed_earlier(make_app):
    assert not _shown(make_app(dismissed=True))


def test_dismiss_hides_and_is_remembered(make_app):
    from app import config

    app = make_app()
    app.engine_banner_dismiss_btn.invoke()
    assert not _shown(app)
    assert config.load_config()["gpu_reminder_dismissed"] is True


def test_switch_confirms_launches_setup_and_closes(make_app, monkeypatch, tmp_path):
    app = make_app()
    asked = []
    monkeypatch.setattr(messagebox, "askyesno", lambda *a, **k: asked.append(a) or True)
    calls = []
    monkeypatch.setattr(subprocess, "Popen", lambda cmd, **kw: calls.append((cmd, kw)))
    closed = []
    monkeypatch.setattr(app, "request_close", lambda: closed.append(1))
    app.engine_banner_switch_btn.invoke()
    assert "(about 2.6 GB). Continue?" in asked[0][1]
    ((cmd, kw),) = calls
    assert cmd[3:] == ["--switch", "gpu", "--wait-pid", str(os.getpid())]
    assert kw["env"]["CAMPAIGNSCRIBE_HOME"] == str(tmp_path)
    assert closed == [1]


def test_switch_declined_does_nothing(make_app, monkeypatch):
    app = make_app()
    monkeypatch.setattr(messagebox, "askyesno", lambda *a, **k: False)
    calls = []
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: calls.append(a))
    closed = []
    monkeypatch.setattr(app, "request_close", lambda: closed.append(1))
    app.engine_banner_switch_btn.invoke()
    assert not calls and not closed
    assert _shown(app)


def test_switch_refused_while_a_job_runs(make_app, monkeypatch):
    app = make_app()
    monkeypatch.setattr(app, "is_busy", lambda: True)
    infos = []
    monkeypatch.setattr(messagebox, "showinfo", lambda *a, **k: infos.append(a))
    monkeypatch.setattr(messagebox, "askyesno", lambda *a, **k: pytest.fail("should not ask"))
    calls = []
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: calls.append(a))
    app.engine_banner_switch_btn.invoke()
    assert infos[0][1] == "Finish or cancel the running job before switching the speech engine."
    assert not calls
