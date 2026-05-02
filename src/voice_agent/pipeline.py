"""Pipeline builder for the voice AI agent."""

from __future__ import annotations

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
)
from pipecat.services.aws.nova_sonic.llm import AWSNovaSonicLLMService
from pipecat.transports.base_transport import BaseTransport

from voice_agent.config import AgentConfig


async def build_pipeline(
    transport: BaseTransport,
    llm: AWSNovaSonicLLMService,
    config: AgentConfig,
    context: LLMContext,
) -> tuple[Pipeline, PipelineTask, LLMContextAggregatorPair]:
    """Build the voice agent pipeline, task, and context aggregator pair.

    The Nova Sonic service requires an LLMContextFrame before it can finish
    connecting; that frame is produced by the user-side context aggregator
    once the pipeline starts running. The aggregator pair is returned so the
    caller can wire up event handlers and queue a kickoff frame on connect.
    """
    aggregators = LLMContextAggregatorPair(
        context,
        user_params=LLMUserAggregatorParams(vad_analyzer=SileroVADAnalyzer()),
    )

    pipeline = Pipeline([
        transport.input(),
        aggregators.user(),
        llm,
        transport.output(),
        aggregators.assistant(),
    ])

    task = PipelineTask(
        pipeline,
        params=PipelineParams(
            audio_in_sample_rate=config.input_sample_rate,
            audio_out_sample_rate=config.output_sample_rate,
            enable_metrics=True,
            enable_usage_metrics=True,
        ),
    )

    return pipeline, task, aggregators
