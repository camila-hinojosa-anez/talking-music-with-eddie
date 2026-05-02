"""Unit tests for Eddie's research_music_topic tool."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from voice_agent import functions


class TestToolsSchema:
    def test_tools_is_tools_schema(self) -> None:
        from pipecat.adapters.schemas.tools_schema import ToolsSchema

        assert isinstance(functions.TOOLS, ToolsSchema)

    def test_contains_research_music_topic(self) -> None:
        names = [t.name for t in functions.TOOLS.standard_tools]
        assert "research_music_topic" in names

    def test_research_has_topic_param(self) -> None:
        tool = next(
            t for t in functions.TOOLS.standard_tools if t.name == "research_music_topic"
        )
        assert "topic" in tool.properties
        assert tool.properties["topic"]["type"] == "string"
        assert "topic" in tool.required


class TestExaQueryBuilder:
    def test_builds_query_with_topic(self) -> None:
        query = functions._build_exa_query("Pearl Jam's Ten")
        assert "Pearl Jam's Ten" in query
        # We expect the query to nudge toward non-obvious content.
        assert "non-obvious" in query.lower() or "lesser-known" in query.lower()


class TestRegisterFunctions:
    def test_registers_research_handler(self) -> None:
        llm = MagicMock()
        functions.register_functions(llm)

        llm.register_function.assert_called_once()
        call_args = llm.register_function.call_args
        assert call_args[0][0] == "research_music_topic"
        assert callable(call_args[0][1])

    @pytest.mark.asyncio
    async def test_handler_returns_facts_on_success(self) -> None:
        llm = MagicMock()
        functions.register_functions(llm)

        handler = llm.register_function.call_args[0][1]
        result_callback = AsyncMock()

        params = MagicMock()
        params.function_name = "research_music_topic"
        params.arguments = {"topic": "the Seattle grunge scene"}
        params.result_callback = result_callback

        with patch.object(
            functions,
            "_research_music_topic",
            new=AsyncMock(return_value="Layne Staley's vocals were partly inspired by..."),
        ):
            await handler(params)

        result_callback.assert_awaited_once()
        result = result_callback.call_args[0][0]
        assert "facts" in result
        assert "Layne Staley" in result["facts"]

    @pytest.mark.asyncio
    async def test_handler_rejects_empty_topic(self) -> None:
        llm = MagicMock()
        functions.register_functions(llm)

        handler = llm.register_function.call_args[0][1]
        result_callback = AsyncMock()

        params = MagicMock()
        params.function_name = "research_music_topic"
        params.arguments = {"topic": "   "}
        params.result_callback = result_callback

        await handler(params)

        result_callback.assert_awaited_once()
        result = result_callback.call_args[0][0]
        assert result.get("error") is True

    @pytest.mark.asyncio
    async def test_handler_returns_error_payload_on_exception(self) -> None:
        llm = MagicMock()
        functions.register_functions(llm)

        handler = llm.register_function.call_args[0][1]
        result_callback = AsyncMock()

        params = MagicMock()
        params.function_name = "research_music_topic"
        params.arguments = {"topic": "Alice in Chains"}
        params.result_callback = result_callback

        with patch.object(
            functions,
            "_research_music_topic",
            new=AsyncMock(side_effect=RuntimeError("Exa down")),
        ):
            await handler(params)

        result_callback.assert_awaited_once()
        result = result_callback.call_args[0][0]
        assert result.get("error") is True
        assert "memory" in result.get("message", "").lower() or "could not" in result.get(
            "message", ""
        ).lower()
