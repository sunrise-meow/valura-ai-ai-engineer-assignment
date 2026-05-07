"""GEMINI_MODEL is restricted to an allowlisted set (see config.py)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from valura.config import Settings


@pytest.fixture(autouse=True)
def _clear_model_env(monkeypatch):
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_RETRY_ATTEMPTS", raising=False)


def test_default_is_gemini_flash(monkeypatch):
    s = Settings(gemini_api_key="", _env_file=None)
    assert s.gemini_model == "gemini-2.5-flash"


def test_only_gemini_2_5_flash_allowed():
    s = Settings(gemini_api_key="", gemini_model="gemini-2.5-flash", _env_file=None)
    assert s.gemini_model == "gemini-2.5-flash"


def test_unknown_models_rejected():
    with pytest.raises(ValidationError):
        Settings(gemini_api_key="", gemini_model="gpt-4o-mini", _env_file=None)

    with pytest.raises(ValidationError):
        Settings(gemini_api_key="", gemini_model="gemini-2.0-flash", _env_file=None)


def test_retry_attempts_default_is_one():
    s = Settings(gemini_api_key="", _env_file=None)
    assert s.gemini_retry_attempts == 1


def test_retry_attempts_must_be_positive():
    with pytest.raises(ValidationError):
        Settings(gemini_api_key="", gemini_retry_attempts=0, _env_file=None)
