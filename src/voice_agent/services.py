"""Nova Sonic service setup and configuration."""

from __future__ import annotations

from pipecat.services.aws.nova_sonic.llm import (
    AudioConfig,
    AWSNovaSonicLLMService,
)
from pipecat.services.aws.nova_sonic.session_continuation import (
    SessionContinuationParams,
)

from voice_agent.config import AgentConfig


def create_nova_sonic_service(config: AgentConfig) -> AWSNovaSonicLLMService:
    """Create configured Nova Sonic service from agent config.

    Tools are provided via the LLMContext, not the constructor, so they are
    not passed here.
    """
    audio_config = AudioConfig(
        input_sample_rate=config.input_sample_rate,
        output_sample_rate=config.output_sample_rate,
    )

    session_continuation = SessionContinuationParams(
        enabled=config.session_continuation_enabled,
        transition_threshold_seconds=config.transition_threshold_seconds,
    )

    return AWSNovaSonicLLMService(
        secret_access_key=config.aws_secret_access_key,
        access_key_id=config.aws_access_key_id,
        region=config.aws_region,
        audio_config=audio_config,
        session_continuation=session_continuation,
        settings=AWSNovaSonicLLMService.Settings(
            model=config.model,
            voice=config.voice,
            system_instruction=config.system_instruction,
        ),
    )
