"""Unit tests for the Nova Sonic service factory."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from voice_agent.config import AgentConfig
from voice_agent.services import create_nova_sonic_service


@pytest.fixture
def valid_config() -> AgentConfig:
    return AgentConfig(
        aws_access_key_id="AKIAIOSFODNN7EXAMPLE",
        aws_secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        aws_region="us-east-1",
        model="amazon.nova-sonic-v1:0",
        voice="matthew",
        system_instruction="You are a helpful assistant.",
        input_sample_rate=16000,
        output_sample_rate=24000,
        session_continuation_enabled=True,
        transition_threshold_seconds=360.0,
    )


@pytest.fixture
def patches():
    """Patch external classes used inside services.py."""
    with patch("voice_agent.services.AWSNovaSonicLLMService") as mock_llm, \
         patch("voice_agent.services.AudioConfig") as mock_audio, \
         patch("voice_agent.services.SessionContinuationParams") as mock_sc:
        yield {"llm": mock_llm, "audio": mock_audio, "sc": mock_sc}


def test_passes_aws_credentials(valid_config, patches) -> None:
    create_nova_sonic_service(valid_config)

    kw = patches["llm"].call_args.kwargs
    assert kw["secret_access_key"] == "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
    assert kw["access_key_id"] == "AKIAIOSFODNN7EXAMPLE"
    assert kw["region"] == "us-east-1"


def test_passes_model_voice_and_system_instruction(valid_config, patches) -> None:
    create_nova_sonic_service(valid_config)

    patches["llm"].Settings.assert_called_once_with(
        model="amazon.nova-sonic-v1:0",
        voice="matthew",
        system_instruction="You are a helpful assistant.",
    )
    kw = patches["llm"].call_args.kwargs
    assert kw["settings"] is patches["llm"].Settings.return_value


def test_configures_audio(valid_config, patches) -> None:
    create_nova_sonic_service(valid_config)

    patches["audio"].assert_called_once_with(
        input_sample_rate=16000,
        output_sample_rate=24000,
    )
    kw = patches["llm"].call_args.kwargs
    assert kw["audio_config"] is patches["audio"].return_value


def test_configures_session_continuation(valid_config, patches) -> None:
    create_nova_sonic_service(valid_config)

    patches["sc"].assert_called_once_with(
        enabled=True,
        transition_threshold_seconds=360.0,
    )
    kw = patches["llm"].call_args.kwargs
    assert kw["session_continuation"] is patches["sc"].return_value


def test_disabled_session_continuation(patches) -> None:
    config = AgentConfig(
        aws_access_key_id="AKIAIOSFODNN7EXAMPLE",
        aws_secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        aws_region="us-east-1",
        session_continuation_enabled=False,
        transition_threshold_seconds=120.0,
    )
    create_nova_sonic_service(config)

    patches["sc"].assert_called_once_with(
        enabled=False,
        transition_threshold_seconds=120.0,
    )


def test_custom_voice_and_region(patches) -> None:
    config = AgentConfig(
        aws_access_key_id="AKIAIOSFODNN7EXAMPLE",
        aws_secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        aws_region="us-west-2",
        voice="tiffany",
    )
    create_nova_sonic_service(config)

    kw = patches["llm"].call_args.kwargs
    assert kw["region"] == "us-west-2"
    patches["llm"].Settings.assert_called_once()
    assert patches["llm"].Settings.call_args.kwargs["voice"] == "tiffany"
