"""Configuration loading and validation for the voice AI agent.

Handles loading AWS credentials, Nova Sonic settings, audio configuration,
and system instructions from environment variables and configuration files.
"""

import os
from dataclasses import dataclass
from pathlib import Path

import dotenv


class ConfigurationError(Exception):
    """Raised when required configuration is missing or invalid."""

    def __init__(
        self,
        missing_vars: list[str] | None = None,
        message: str | None = None,
    ):
        if missing_vars:
            self.message = f"Missing required environment variables: {', '.join(missing_vars)}"
        else:
            self.message = message or "Invalid configuration"
        super().__init__(self.message)


@dataclass
class AgentConfig:
    """Configuration for the voice AI agent."""

    # AWS credentials
    aws_access_key_id: str
    aws_secret_access_key: str
    aws_region: str = "us-east-1"

    # Nova Sonic settings
    model: str = "amazon.nova-2-sonic-v1:0"
    voice: str = "matthew"
    system_instruction: str = "You are a helpful, conversational assistant."

    # Audio settings
    input_sample_rate: int = 16000
    output_sample_rate: int = 24000

    # Session continuation
    session_continuation_enabled: bool = True
    transition_threshold_seconds: float = 360.0

    # Logging
    log_level: str = "INFO"


ALLOWED_REGIONS = {"us-east-1", "us-west-2", "ap-northeast-1"}
ALLOWED_VOICES = {"matthew", "tiffany", "amy"}
REQUIRED_ENV_VARS = ["AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_REGION"]
DEFAULT_SYSTEM_INSTRUCTION = "You are a helpful, conversational assistant."


def load_config() -> AgentConfig:
    """Load and validate agent configuration from environment variables.

    Loads environment variables (with python-dotenv support), validates that
    all required AWS variables are present, and checks that region and voice
    values are within the allowed sets.

    Returns:
        AgentConfig with all values populated.

    Raises:
        ConfigurationError: If required variables are missing or values are invalid.
    """
    dotenv.load_dotenv()

    # Check for all required variables, collecting every missing one
    missing_vars = [var for var in REQUIRED_ENV_VARS if not os.environ.get(var)]
    if missing_vars:
        raise ConfigurationError(missing_vars=missing_vars)

    aws_access_key_id = os.environ["AWS_ACCESS_KEY_ID"]
    aws_secret_access_key = os.environ["AWS_SECRET_ACCESS_KEY"]
    aws_region = os.environ["AWS_REGION"]

    # Validate region against allowed set
    if aws_region not in ALLOWED_REGIONS:
        raise ConfigurationError(
            message=f"Invalid AWS region '{aws_region}'. Must be one of: {', '.join(sorted(ALLOWED_REGIONS))}"
        )

    # Validate voice against allowed set
    voice = os.environ.get("VOICE", "matthew")
    if voice not in ALLOWED_VOICES:
        raise ConfigurationError(
            message=f"Invalid voice '{voice}'. Must be one of: {', '.join(sorted(ALLOWED_VOICES))}"
        )

    # Load optional fields with defaults
    log_level = os.environ.get("LOG_LEVEL", "INFO")

    return AgentConfig(
        aws_access_key_id=aws_access_key_id,
        aws_secret_access_key=aws_secret_access_key,
        aws_region=aws_region,
        voice=voice,
        log_level=log_level,
    )


def load_system_instruction() -> str:
    """Load system instruction from environment variable, file, or default.

    Checks sources in priority order:
    1. ``SYSTEM_INSTRUCTION`` environment variable (if set and non-empty)
    2. ``system_instruction.txt`` file in the current directory (if it exists
       and contains non-empty content)
    3. Falls back to ``DEFAULT_SYSTEM_INSTRUCTION``

    Returns:
        A non-empty string containing the system instruction.
    """
    # 1. Environment variable
    env_value = os.environ.get("SYSTEM_INSTRUCTION", "").strip()
    if env_value:
        return env_value

    # 2. system_instruction.txt file
    instruction_file = Path("system_instruction.txt")
    if instruction_file.is_file():
        file_content = instruction_file.read_text(encoding="utf-8").strip()
        if file_content:
            return file_content

    # 3. Default
    return DEFAULT_SYSTEM_INSTRUCTION
