"""Unit tests for load_system_instruction() function."""

import os
from pathlib import Path

import pytest

from voice_agent.config import DEFAULT_SYSTEM_INSTRUCTION, load_system_instruction


class TestLoadSystemInstruction:
    """Tests for the load_system_instruction() fallback chain."""

    def test_returns_env_var_when_set(self, monkeypatch, tmp_path, monkeypatch_cwd):
        """Env var takes highest priority."""
        monkeypatch.setenv("SYSTEM_INSTRUCTION", "Custom instruction from env")
        assert load_system_instruction() == "Custom instruction from env"

    def test_env_var_takes_priority_over_file(self, monkeypatch, tmp_path, monkeypatch_cwd):
        """Env var wins even when file also exists."""
        monkeypatch.setenv("SYSTEM_INSTRUCTION", "From env")
        (tmp_path / "system_instruction.txt").write_text("From file", encoding="utf-8")
        assert load_system_instruction() == "From env"

    def test_returns_file_content_when_no_env_var(self, monkeypatch, tmp_path, monkeypatch_cwd):
        """Falls back to file when env var is absent."""
        monkeypatch.delenv("SYSTEM_INSTRUCTION", raising=False)
        (tmp_path / "system_instruction.txt").write_text("Instruction from file", encoding="utf-8")
        assert load_system_instruction() == "Instruction from file"

    def test_returns_default_when_no_env_var_and_no_file(self, monkeypatch, tmp_path, monkeypatch_cwd):
        """Falls back to default when neither source is available."""
        monkeypatch.delenv("SYSTEM_INSTRUCTION", raising=False)
        assert load_system_instruction() == DEFAULT_SYSTEM_INSTRUCTION

    def test_skips_empty_env_var(self, monkeypatch, tmp_path, monkeypatch_cwd):
        """Empty env var is treated as unset."""
        monkeypatch.setenv("SYSTEM_INSTRUCTION", "")
        assert load_system_instruction() == DEFAULT_SYSTEM_INSTRUCTION

    def test_skips_whitespace_only_env_var(self, monkeypatch, tmp_path, monkeypatch_cwd):
        """Whitespace-only env var is treated as unset."""
        monkeypatch.setenv("SYSTEM_INSTRUCTION", "   \n  ")
        assert load_system_instruction() == DEFAULT_SYSTEM_INSTRUCTION

    def test_skips_empty_file(self, monkeypatch, tmp_path, monkeypatch_cwd):
        """Empty file is skipped, falls back to default."""
        monkeypatch.delenv("SYSTEM_INSTRUCTION", raising=False)
        (tmp_path / "system_instruction.txt").write_text("", encoding="utf-8")
        assert load_system_instruction() == DEFAULT_SYSTEM_INSTRUCTION

    def test_skips_whitespace_only_file(self, monkeypatch, tmp_path, monkeypatch_cwd):
        """Whitespace-only file is skipped, falls back to default."""
        monkeypatch.delenv("SYSTEM_INSTRUCTION", raising=False)
        (tmp_path / "system_instruction.txt").write_text("   \n\t  ", encoding="utf-8")
        assert load_system_instruction() == DEFAULT_SYSTEM_INSTRUCTION

    def test_result_is_always_nonempty(self, monkeypatch, tmp_path, monkeypatch_cwd):
        """Result is always a non-empty string regardless of inputs."""
        monkeypatch.delenv("SYSTEM_INSTRUCTION", raising=False)
        result = load_system_instruction()
        assert isinstance(result, str)
        assert len(result) > 0

    def test_env_var_is_stripped(self, monkeypatch, tmp_path, monkeypatch_cwd):
        """Leading/trailing whitespace is stripped from env var value."""
        monkeypatch.setenv("SYSTEM_INSTRUCTION", "  padded instruction  ")
        assert load_system_instruction() == "padded instruction"

    def test_file_content_is_stripped(self, monkeypatch, tmp_path, monkeypatch_cwd):
        """Leading/trailing whitespace is stripped from file content."""
        monkeypatch.delenv("SYSTEM_INSTRUCTION", raising=False)
        (tmp_path / "system_instruction.txt").write_text("\n  file instruction  \n", encoding="utf-8")
        assert load_system_instruction() == "file instruction"


@pytest.fixture
def monkeypatch_cwd(monkeypatch, tmp_path):
    """Change working directory to tmp_path so file lookups are isolated."""
    monkeypatch.chdir(tmp_path)
