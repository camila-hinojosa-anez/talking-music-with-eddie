"""Bot entry point for the voice AI agent."""

from __future__ import annotations

import logging

from pipecat.frames.frames import LLMRunFrame
from pipecat.pipeline.runner import PipelineRunner
from pipecat.processors.aggregators.llm_context import LLMContext

from voice_agent.config import load_config, load_system_instruction
from voice_agent.functions import TOOLS, register_functions
from voice_agent.pipeline import build_pipeline
from voice_agent.services import create_nova_sonic_service
from voice_agent.transport import create_transport

logger = logging.getLogger(__name__)


async def bot(runner_args):
    """Main bot entry point compatible with Pipecat development runner."""
    config = load_config()

    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=getattr(logging, config.log_level.upper(), logging.INFO),
    )

    config.system_instruction = load_system_instruction()

    transport = await create_transport(runner_args)
    llm = create_nova_sonic_service(config)
    register_functions(llm)

    context = LLMContext(tools=TOOLS)
    pipeline, task, aggregators = await build_pipeline(transport, llm, config, context)

    transport_type = type(transport).__name__
    logger.info(
        "Voice agent started: transport=%s, model=%s, voice=%s",
        transport_type,
        config.model,
        config.voice,
    )

    @transport.event_handler("on_client_connected")
    async def on_connected(transport, client):
        session_id = getattr(client, "session_id", None) or id(client)
        logger.info("Client connected: session_id=%s", session_id)
        # Kick off the conversation: seed a developer message and queue an
        # LLMRunFrame so the user-side aggregator emits an LLMContextFrame
        # that lets Nova Sonic finish connecting and respond.
        context.add_message(
            {
                "role": "developer",
                "content": (
                    "Camila just joined. Open with your signature greeting "
                    "and ask her what music topic she wants to dig into "
                    "today. Do not mention any tools or systems."
                ),
            }
        )
        await task.queue_frames([LLMRunFrame()])

    @transport.event_handler("on_client_disconnected")
    async def on_disconnected(transport, client):
        session_id = getattr(client, "session_id", None) or id(client)
        logger.info("Client disconnected: session_id=%s", session_id)
        await task.cancel()

    runner = PipelineRunner(handle_sigint=True)
    await runner.run(task)


if __name__ == "__main__":
    from pipecat.runner.run import main

    main()
