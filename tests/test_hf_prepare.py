from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("hf_prepare", ROOT / "scripts" / "hf_prepare.py")
hf_prepare = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(hf_prepare)


def test_assets_are_private_names() -> None:
    for asset in hf_prepare.ASSETS.values():
        assert asset == asset.lower()
        assert asset.startswith("donniefi/")
        assert "hamono-petty-v1" in asset


def test_dry_run_commands_are_private_and_token_free() -> None:
    commands = hf_prepare.commands()
    text = "\n".join(" ".join(command) for command in commands)
    assert "--private" in text
    assert "HF_TOKEN" not in text
    assert "hf_" not in text.replace("hf ", "")


def test_check_passes_on_prep_tree() -> None:
    hf_prepare.check()


def test_fake_token_is_detected() -> None:
    assert hf_prepare.TOKEN_RE.search("hf_" + "a" * 24)
    assert not hf_prepare.TOKEN_RE.search("HF_TOKEN")
