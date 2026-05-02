"""Transport factory for real-time audio streaming.

Creates the appropriate transport (SmallWebRTCTransport or DailyTransport)
based on the runtime environment and runner arguments.
"""

from __future__ import annotations

from pipecat.transports.base_transport import BaseTransport, TransportParams


async def create_transport(runner_args) -> BaseTransport:
    """Create transport from runner arguments.

    Inspects the runner_args type to determine whether to create a
    SmallWebRTCTransport (local development) or DailyTransport (production).

    Both transports are configured with audio enabled and video disabled.

    Args:
        runner_args: Runner arguments provided by the Pipecat development
            runner. Either ``SmallWebRTCRunnerArguments`` or
            ``DailyRunnerArguments``.

    Returns:
        A configured transport instance.

    Raises:
        ValueError: If runner_args is not a recognised type.
    """
    # Lazy imports to avoid pulling in optional dependencies (e.g. the
    # ``daily`` SDK) when they are not needed for the current transport.
    from pipecat.runner.types import DailyRunnerArguments, SmallWebRTCRunnerArguments

    if isinstance(runner_args, SmallWebRTCRunnerArguments):
        from pipecat.transports.smallwebrtc.transport import SmallWebRTCTransport

        params = TransportParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            video_in_enabled=False,
            video_out_enabled=False,
        )
        return SmallWebRTCTransport(
            webrtc_connection=runner_args.webrtc_connection,
            params=params,
        )

    if isinstance(runner_args, DailyRunnerArguments):
        from pipecat.transports.daily.transport import DailyParams, DailyTransport

        params = DailyParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            video_in_enabled=False,
            video_out_enabled=False,
        )
        return DailyTransport(
            room_url=runner_args.room_url,
            token=runner_args.token,
            bot_name="Voice Agent",
            params=params,
        )

    raise ValueError(f"Unsupported runner arguments type: {type(runner_args).__name__}")
