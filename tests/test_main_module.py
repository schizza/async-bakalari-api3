"""Tests for async_bakalari_api.__main__."""

import runpy
import sys

from async_bakalari_api import bakalari_demo
import pytest


def test_main_module_invokes_demo_main(monkeypatch):
    """Execute async_bakalari_api.__main__ and verify that bakalari_demo.main() is called.

    We monkeypatch the real demo main to avoid running the actual demo logic.
    """

    calls = {"count": 0}

    def fake_main():
        calls["count"] += 1

    # Patch the entrypoint the way __main__ imports it: `from async_bakalari_api.bakalari_demo import main`
    monkeypatch.setattr(
        "async_bakalari_api.bakalari_demo.main", fake_main, raising=False
    )

    # Execute the package __main__ as a script
    runpy.run_module("async_bakalari_api.__main__", run_name="__main__")

    assert calls["count"] == 1


@pytest.mark.parametrize(
    ("flag", "expected"),
    [("-r", True), ("--recursive", True), ("-nr", False), (None, True)],
)
def test_recursive_flag_short_and_long_form(monkeypatch, flag, expected):
    """-r and --recursive are two spellings of one flag, -nr turns it off."""
    captured = {}

    async def fake_runme(args):
        captured["args"] = args

    monkeypatch.setattr(bakalari_demo, "runme", fake_runme)
    monkeypatch.setattr(bakalari_demo, "configure_logging", lambda *_: None)
    argv = ["bakalari", "-N", *([flag] if flag else []), "schools", "-l"]
    monkeypatch.setattr(sys, "argv", argv)

    bakalari_demo.main()

    assert captured["args"].recursive is expected
