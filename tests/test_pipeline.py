"""Unit tests for the pipeline builder."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from voice_agent.config import AgentConfig
from voice_agent.pipeline import build_pipeline


@pytest.fixture
def valid_config() -> AgentConfig:
    return AgentConfig(
        aws_access_key_id="AKIAIOSFODNN7EXAMPLE",
        aws_secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        aws_region="us-east-1",
        input_sample_rate=16000,
        output_sample_rate=24000,
    )


@pytest.fixture
def patches():
    with patch("voice_agent.pipeline.Pipeline") as mock_pipeline, \
         patch("voice_agent.pipeline.PipelineTask") as mock_task, \
         patch("voice_agent.pipeline.PipelineParams") as mock_params, \
         patch("voice_agent.pipeline.LLMContextAggregatorPair") as mock_pair, \
         patch("voice_agent.pipeline.SileroVADAnalyzer"), \
         patch("voice_agent.pipeline.LLMUserAggregatorParams"):
        # Configure aggregator pair mock to expose user/assistant aggregators.
        pair_instance = mock_pair.return_value
        pair_instance.user.return_value = MagicMock(name="user_agg")
        pair_instance.assistant.return_value = MagicMock(name="assistant_agg")
        yield {
            "Pipeline": mock_pipeline,
            "PipelineTask": mock_task,
            "PipelineParams": mock_params,
            "Pair": mock_pair,
            "pair_instance": pair_instance,
        }


@pytest.mark.asyncio
async def test_pipeline_has_five_processors(valid_config, patches) -> None:
    transport = MagicMock()
    llm = MagicMock()
    context = MagicMock()

    await build_pipeline(transport, llm, valid_config, context)

    processors = patches["Pipeline"].call_args.args[0]
    assert len(processors) == 5


@pytest.mark.asyncio
async def test_pipeline_processor_order(valid_config, patches) -> None:
    transport = MagicMock()
    llm = MagicMock()
    context = MagicMock()

    transport_input = MagicMock(name="transport_input")
    transport_output = MagicMock(name="transport_output")
    transport.input.return_value = transport_input
    transport.output.return_value = transport_output

    user_agg = patches["pair_instance"].user.return_value
    assistant_agg = patches["pair_instance"].assistant.return_value

    await build_pipeline(transport, llm, valid_config, context)

    processors = patches["Pipeline"].call_args.args[0]
    assert processors == [transport_input, user_agg, llm, transport_output, assistant_agg]


@pytest.mark.asyncio
async def test_pipeline_params_sample_rates(valid_config, patches) -> None:
    transport = MagicMock()
    llm = MagicMock()
    context = MagicMock()

    await build_pipeline(transport, llm, valid_config, context)

    kw = patches["PipelineParams"].call_args.kwargs
    assert kw["audio_in_sample_rate"] == 16000
    assert kw["audio_out_sample_rate"] == 24000
    assert kw["enable_metrics"] is True
    assert kw["enable_usage_metrics"] is True


@pytest.mark.asyncio
async def test_returns_pipeline_task_and_aggregators(valid_config, patches) -> None:
    transport = MagicMock()
    llm = MagicMock()
    context = MagicMock()

    pipeline, task, aggregators = await build_pipeline(transport, llm, valid_config, context)

    assert pipeline is patches["Pipeline"].return_value
    assert task is patches["PipelineTask"].return_value
    assert aggregators is patches["pair_instance"]


@pytest.mark.asyncio
async def test_aggregator_pair_uses_context(valid_config, patches) -> None:
    transport = MagicMock()
    llm = MagicMock()
    context = MagicMock()

    await build_pipeline(transport, llm, valid_config, context)

    patches["Pair"].assert_called_once()
    assert patches["Pair"].call_args.args[0] is context
