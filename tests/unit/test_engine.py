"""Speech-engine helpers: installed profile, the GPU reminder rule, switch wording and command."""

from __future__ import annotations

import pytest

from app.core import engine

_NO_CUDA = {"recommendation": "cpu_no_cuda", "smi_gpu_name": "NVIDIA GeForce RTX 4080"}


def _installed(monkeypatch, tmp_path, mode="installed", profile="cpu"):
    monkeypatch.setattr(engine.paths, "mode", lambda: mode)
    monkeypatch.setattr(engine.paths, "app_home", lambda: tmp_path)
    state = {"profile": profile} if profile else None
    monkeypatch.setattr(engine.bootstrap_core, "read_state", lambda: state)


def test_installed_profile_reads_state(monkeypatch, tmp_path):
    _installed(monkeypatch, tmp_path, profile="cpu")
    assert engine.installed_profile() == "cpu"
    _installed(monkeypatch, tmp_path, profile="gpu")
    assert engine.installed_profile() == "gpu"


@pytest.mark.parametrize(
    ("mode", "profile"), [("dev", "cpu"), ("installed", None), ("installed", "weird")]
)
def test_installed_profile_none_outside_a_valid_install(monkeypatch, tmp_path, mode, profile):
    _installed(monkeypatch, tmp_path, mode=mode, profile=profile)
    assert engine.installed_profile() is None


def test_reminder_due_for_cpu_engine_with_unused_nvidia_gpu(monkeypatch, tmp_path):
    _installed(monkeypatch, tmp_path, profile="cpu")
    assert engine.gpu_reminder_due(_NO_CUDA, {"gpu_reminder_dismissed": False}) is True
    assert engine.gpu_reminder_due(_NO_CUDA, {}) is True


def test_reminder_not_due_once_dismissed(monkeypatch, tmp_path):
    _installed(monkeypatch, tmp_path, profile="cpu")
    assert engine.gpu_reminder_due(_NO_CUDA, {"gpu_reminder_dismissed": True}) is False


@pytest.mark.parametrize("rec", ["cpu_slow", "cuda", "cpu_unavailable", None])
def test_reminder_not_due_without_an_unused_gpu(monkeypatch, tmp_path, rec):
    _installed(monkeypatch, tmp_path, profile="cpu")
    assert engine.gpu_reminder_due({"recommendation": rec}, {}) is False


def test_reminder_not_due_for_gpu_engine_or_dev(monkeypatch, tmp_path):
    _installed(monkeypatch, tmp_path, profile="gpu")
    assert engine.gpu_reminder_due(_NO_CUDA, {}) is False
    _installed(monkeypatch, tmp_path, mode="dev", profile="cpu")
    assert engine.gpu_reminder_due(_NO_CUDA, {}) is False


def test_confirm_text_to_gpu_is_unchanged():
    assert engine.switch_confirm_text("gpu") == (
        "CampaignScribe will close and download the other speech engine (about 2.6 GB). Continue?"
    )


def test_confirm_text_to_cpu_warns_about_speed():
    assert engine.switch_confirm_text("cpu") == (
        "Transcription is several times slower on the CPU engine than on an NVIDIA GPU.\n\n"
        "CampaignScribe will close and download the CPU speech engine (about 300 MB). "
        "You can switch back to GPU in Settings at any time. Continue?"
    )


def test_switch_command(tmp_path):
    assert engine.switch_command(tmp_path, "gpu", 4321) == [
        str(tmp_path / "python" / "pythonw.exe"),
        "-B",
        str(tmp_path / "bootstrap" / "launcher.py"),
        "--switch",
        "gpu",
        "--wait-pid",
        "4321",
    ]
