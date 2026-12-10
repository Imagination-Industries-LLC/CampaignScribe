"""Status bar wording when the CPU engine is installed on a machine with an NVIDIA GPU,
and open_settings surviving an engine switch that closes the app."""

from __future__ import annotations

import tkinter as tk

import pytest

pytestmark = pytest.mark.gui

_NO_CUDA = {
    "recommendation": "cpu_no_cuda",
    "torch_version": "2.11.0+cpu",
    "torch_cuda_version": None,
    "smi_gpu_name": "NVIDIA GeForce RTX 4080",
}


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setattr("app.ui.app_window.check_gpu", lambda: dict(_NO_CUDA))
    from app.data import db

    db.init_db()
    try:
        from app.ui.app_window import AppWindow

        win = AppWindow()
    except tk.TclError as e:
        pytest.skip(f"No display: {e}")
    win.withdraw()
    win.update_idletasks()
    try:
        yield win
    finally:
        try:
            win.destroy()
        except tk.TclError:
            pass  # the test already destroyed it


def _engine(monkeypatch, mode, profile):
    from app.core import engine

    monkeypatch.setattr(engine.paths, "mode", lambda: mode)
    state = {"profile": profile} if profile else None
    monkeypatch.setattr(engine.bootstrap_core, "read_state", lambda: state)


def test_cpu_engine_with_gpu_points_to_settings(app, monkeypatch):
    _engine(monkeypatch, "installed", "cpu")
    app._update_status_bar()
    msg = app.status_var.get()
    assert msg == (
        "CPU engine installed — NVIDIA GeForce RTX 4080 is not being used. "
        "Switch to GPU in Settings for much faster transcription. torch 2.11.0+cpu"
    )


def test_gpu_engine_without_cuda_keeps_driver_advice(app, monkeypatch):
    _engine(monkeypatch, "installed", "gpu")
    app._update_status_bar()
    msg = app.status_var.get()
    assert "PyTorch can't use it" in msg
    assert "Update NVIDIA driver" in msg


def test_dev_mode_keeps_driver_advice(app, monkeypatch):
    _engine(monkeypatch, "dev", "cpu")
    app._update_status_bar()
    assert "Update NVIDIA driver" in app.status_var.get()


def test_unreadable_state_keeps_driver_advice(app, monkeypatch):
    _engine(monkeypatch, "installed", None)
    app._update_status_bar()
    assert "Update NVIDIA driver" in app.status_var.get()


def test_open_settings_survives_app_closed_by_dialog(app, monkeypatch):
    """Switching the speech engine destroys the main window from inside the dialog."""

    class _ClosingSettings(tk.Toplevel):
        def __init__(self, master, initial_provider=None):
            super().__init__(master)
            self.after(0, master.destroy)

    monkeypatch.setattr("app.ui.app_window.SettingsDialog", _ClosingSettings)
    app.open_settings()  # must not raise TclError: application has been destroyed
