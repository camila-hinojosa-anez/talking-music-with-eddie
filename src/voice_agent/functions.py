"""Tool registry for Eddie's music research.

Exposes a single tool, ``research_music_topic``, that takes a music topic
and returns 2-3 genuinely interesting, non-obvious facts curated for a
podcast-style conversation. The pipeline is:

    Exa neural search (with a prompt that filters out trivial results)
        |
        v
    Amazon Nova Micro re-rank (picks the most interesting highlights)
        |
        v
    Returns a short string of facts ready to be hilados by Nova Sonic.
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any

import boto3
from exa_py import Exa
from loguru import logger
from pipecat.adapters.schemas.function_schema import FunctionSchema
from pipecat.adapters.schemas.tools_schema import ToolsSchema
from pipecat.services.aws.nova_sonic.llm import AWSNovaSonicLLMService


# ---------------------------------------------------------------------------
# Tool schema
# ---------------------------------------------------------------------------

_research_function = FunctionSchema(
    name="research_music_topic",
    description=(
        "Research a music topic and return 2-3 genuinely interesting, "
        "non-obvious facts or stories about it. Use this whenever Camila "
        "brings up a band, album, era, scene, or musician you want to "
        "discuss in depth. Returns curated highlights that are good "
        "conversation fodder for a music podcast."
    ),
    properties={
        "topic": {
            "type": "string",
            "description": (
                "The music topic to research. Examples: 'the Seattle "
                "grunge scene of the early 90s', 'the recording of Pearl "
                "Jam's Ten', 'Layne Staley's vocal style'. Be specific "
                "enough to get good results."
            ),
        },
    },
    required=["topic"],
)

TOOLS: ToolsSchema = ToolsSchema(standard_tools=[_research_function])


# ---------------------------------------------------------------------------
# Tunables
# ---------------------------------------------------------------------------

EXA_NUM_RESULTS = 6
NOVA_MICRO_MODEL_ID = "amazon.nova-micro-v1:0"

# Domains that mostly return surface-level results. Excluding these forces
# Exa toward fan blogs, deep-dive essays, archived interviews, etc.
_EXCLUDED_DOMAINS = [
    "wikipedia.org",
    "allmusic.com",
    "rollingstone.com",
    "billboard.com",
    "last.fm",
    "genius.com",
]


# ---------------------------------------------------------------------------
# Exa search
# ---------------------------------------------------------------------------


def _build_exa_query(topic: str) -> str:
    return (
        f"A non-obvious essay, fan analysis, archived interview, or "
        f"behind-the-scenes anecdote about {topic}. Lesser-known "
        f"biographical details, cultural context, recording stories, or "
        f"things a casual listener wouldn't know. Not greatest-hits lists. "
        f"Not Wikipedia-style summaries."
    )


def _exa_search_sync(topic: str) -> list[dict[str, str]]:
    api_key = os.environ.get("EXA_API_KEY")
    if not api_key:
        raise RuntimeError("EXA_API_KEY environment variable is not set")

    query = _build_exa_query(topic)
    logger.info("=" * 70)
    logger.info(f"[Eddie research] TOPIC: {topic}")
    logger.info(f"[Eddie research] EXA QUERY: {query}")

    exa = Exa(api_key=api_key)
    results = exa.search_and_contents(
        query,
        type="auto",
        num_results=EXA_NUM_RESULTS,
        highlights=True,
        exclude_domains=_EXCLUDED_DOMAINS,
    )

    parsed = [
        {
            "title": r.title or "",
            "url": r.url or "",
            "highlights": " ".join(r.highlights or []),
        }
        for r in results.results
    ]

    logger.info(f"[Eddie research] EXA RETURNED {len(parsed)} results:")
    for i, c in enumerate(parsed, 1):
        snippet = c["highlights"][:200].replace("\n", " ")
        title = c["title"] or "(no title)"
        ellipsis = "..." if len(c["highlights"]) > 200 else ""
        logger.info(f"  [{i}] {title}")
        logger.info(f"      url: {c['url']}")
        logger.info(f"      highlights: {snippet}{ellipsis}")

    return parsed


async def _exa_search(topic: str) -> list[dict[str, str]]:
    return await asyncio.to_thread(_exa_search_sync, topic)


# ---------------------------------------------------------------------------
# Nova Micro re-rank
# ---------------------------------------------------------------------------


def _rerank_prompt(topic: str, candidates: list[dict[str, str]]) -> str:
    candidates_text = "\n\n".join(
        f"[{i + 1}] {c['title']}\n{c['highlights']}"
        for i, c in enumerate(candidates)
        if c["highlights"]
    )
    return (
        f"You are curating content for a music podcast. The host wants "
        f"genuinely interesting, non-obvious facts that an informed music "
        f"fan would react to with 'oh wow, I didn't know that.'\n\n"
        f"The topic is: {topic}\n\n"
        f"Here are search results with highlighted excerpts:\n\n"
        f"{candidates_text}\n\n"
        f"Select the 2 or 3 most interesting facts from these excerpts. "
        f"Discard anything trivial, basic, or already widely known. "
        f"Discard greatest-hits-style summaries.\n\n"
        f"For each fact, write one concise spoken sentence stating the "
        f"fact itself. Do not number them, do not use bullets, do not add "
        f"commentary about why it's interesting. Just the bare facts, "
        f"separated by line breaks. Be punchy and specific."
    )


def _rerank_sync(topic: str, candidates: list[dict[str, str]]) -> str:
    region = os.environ.get("AWS_REGION", "us-east-1")
    client = boto3.client("bedrock-runtime", region_name=region)

    response = client.invoke_model(
        modelId=NOVA_MICRO_MODEL_ID,
        body=json.dumps(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": [{"text": _rerank_prompt(topic, candidates)}],
                    }
                ],
                "inferenceConfig": {"max_new_tokens": 400, "temperature": 0.4},
            }
        ),
    )
    body = json.loads(response["body"].read())
    facts = body["output"]["message"]["content"][0]["text"].strip()

    logger.info("[Eddie research] NOVA MICRO PICKED:")
    for line in facts.splitlines():
        line = line.strip()
        if line:
            logger.info(f"  > {line}")
    logger.info("=" * 70)

    return facts


async def _rerank(topic: str, candidates: list[dict[str, str]]) -> str:
    return await asyncio.to_thread(_rerank_sync, topic, candidates)


# ---------------------------------------------------------------------------
# Top-level orchestration
# ---------------------------------------------------------------------------


async def _research_music_topic(topic: str) -> str:
    candidates = await _exa_search(topic)
    if not candidates:
        return f"No interesting results found about {topic}."
    return await _rerank(topic, candidates)


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register_functions(llm: AWSNovaSonicLLMService) -> None:
    """Register Eddie's tool handlers with the Nova Sonic service."""

    async def handle_research(params) -> None:
        topic = (params.arguments or {}).get("topic", "").strip()
        if not topic:
            await params.result_callback(
                {"error": True, "message": "Need a topic to research."}
            )
            return
        try:
            facts = await _research_music_topic(topic)
            await params.result_callback({"facts": facts})
        except Exception as e:
            logger.error(
                f"research_music_topic failed: name={params.function_name}, "
                f"error={type(e).__name__}: {e}"
            )
            await params.result_callback(
                {
                    "error": True,
                    "message": (
                        "Could not pull research on that one. Just riff "
                        "from memory."
                    ),
                }
            )

    llm.register_function("research_music_topic", handle_research)
