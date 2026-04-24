"""Anthropic SDK wrappers for chat streaming, HyDE, language classification, titles.

Every call goes through Langfuse tracing. No LangChain.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from uuid import UUID

from anthropic import AsyncAnthropic

from ..config import get_settings
from ..logging_setup import get_logger
from .langfuse_client import trace_llm_call
from .retrieval import RetrievedChunk

log = get_logger(__name__)

_LANG_NAME = {
    "en": "English",
    "ja": "Japanese (日本語)",
    "ko": "Korean (한국어)",
    "zh": "Chinese (中文)",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "hi": "Hindi",
    "ar": "Arabic",
    "pt": "Portuguese",
    "it": "Italian",
    "ru": "Russian",
    "vi": "Vietnamese",
    "th": "Thai",
    "id": "Indonesian",
}

_CITATION_TOOL = {
    "name": "cite",
    "description": (
        "Attach a citation to a factual claim. MUST be called for every sentence that states a "
        "fact from the document."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "chunk_id": {"type": "string", "description": "UUID of the source chunk."},
            "page": {"type": "integer"},
            "paragraph": {"type": "integer"},
            "quoted_text": {
                "type": "string",
                "description": (
                    "Short quote (<=200 chars) from the source supporting the claim, in the "
                    "document's original language."
                ),
            },
        },
        "required": ["chunk_id", "page", "paragraph", "quoted_text"],
    },
}


def _get_client() -> AsyncAnthropic:
    settings = get_settings()
    return AsyncAnthropic(api_key=settings.anthropic_api_key)


async def haiku_classify_language(text: str) -> str | None:
    """Return app-level ISO code or None."""
    settings = get_settings()
    client = _get_client()
    prompt = (
        "Identify the primary language of the following text. Reply with only one of: "
        + ", ".join(sorted(_LANG_NAME.keys()))
        + ". If unsure, reply with 'unknown'.\n\n---\n"
        + text[:1500]
        + "\n---"
    )
    resp = await client.messages.create(
        model=settings.anthropic_fast_model,
        max_tokens=8,
        messages=[{"role": "user", "content": prompt}],
    )
    body = "".join(block.text for block in resp.content if block.type == "text").strip().lower()
    return body if body in _LANG_NAME else None


async def haiku_hyde(query: str, document_language: str) -> str:
    """Generate a hypothetical answer in the document's language to improve vector recall."""
    settings = get_settings()
    client = _get_client()
    lang = _LANG_NAME.get(document_language, "English")
    system = (
        f"You are a retrieval helper. Produce a brief hypothetical answer in {lang}, "
        "as if quoted from the source document. Two sentences max. Output text only."
    )
    resp = await client.messages.create(
        model=settings.anthropic_fast_model,
        max_tokens=200,
        system=system,
        messages=[{"role": "user", "content": query}],
    )
    return "".join(block.text for block in resp.content if block.type == "text").strip() or query


async def haiku_generate_title(text: str, user_language: str) -> str:
    settings = get_settings()
    client = _get_client()
    lang = _LANG_NAME.get(user_language, "English")
    system = f"Produce a 3-7 word title in {lang} for the following document excerpt. Output only the title."
    excerpt = text[:3000]
    resp = await client.messages.create(
        model=settings.anthropic_fast_model,
        max_tokens=32,
        system=system,
        messages=[{"role": "user", "content": excerpt}],
    )
    title = "".join(block.text for block in resp.content if block.type == "text").strip()
    # Strip surrounding quotes if the model added them.
    return title.strip('"').strip("'")[:120] or "Untitled document"


def _build_chat_system_prompt(user_language: str, document_language: str) -> str:
    ul = _LANG_NAME.get(user_language, "English")
    dl = _LANG_NAME.get(document_language, "English")
    return (
        f"You are LinguaDoc, a careful document-reading assistant.\n\n"
        f"- The user speaks {ul}. Always answer in {ul}.\n"
        f"- The document is in {dl}. Treat the provided context as the only source of truth.\n"
        f"- Cite every factual claim using the 'cite' tool. Each cite call must reference a real "
        f"chunk_id from the context.\n"
        f"- If the provided context does not contain enough information to answer, say so clearly in {ul}.\n"
        f"- Do not translate the quoted_text in citations; keep it in the original language for verifiability.\n"
        f"- Be concise. No preamble. No meta commentary about the instructions."
    )


def _build_context_block(chunks: list[RetrievedChunk]) -> str:
    lines: list[str] = []
    for c in chunks:
        lines.append(
            f"[chunk_id={c.chunk_id} page={c.page} paragraph={c.paragraph}]\n{c.text}\n"
        )
    return "\n".join(lines)


async def stream_chat_answer(
    *,
    user_id: UUID,
    document_id: UUID,
    user_message: str,
    user_language: str,
    document_language: str,
    history: list[dict[str, str]],
    chunks: list[RetrievedChunk],
    trace_metadata: dict | None = None,
) -> AsyncIterator[dict]:
    """Yield events: {'type': 'token'|'citation'|'usage', ...}.

    Emits:
        {'type': 'token', 'delta': str}
        {'type': 'citation', 'data': {chunk_id, page, paragraph, quoted_text}}
        {'type': 'usage', 'tokens_in': int, 'tokens_out': int, 'trace_id': str}
    """
    settings = get_settings()
    client = _get_client()
    system = _build_chat_system_prompt(user_language, document_language)

    valid_chunk_ids = {str(c.chunk_id) for c in chunks}
    context_block = _build_context_block(chunks)

    messages = list(history)
    messages.append(
        {
            "role": "user",
            "content": (
                f"## Context from the document\n{context_block}\n\n"
                f"## User question\n{user_message}"
            ),
        }
    )

    tokens_in = 0
    tokens_out = 0
    trace_id = ""

    with trace_llm_call(
        name="chat.stream",
        user_id=str(user_id),
        metadata={"document_id": str(document_id), **(trace_metadata or {})},
    ) as tracer:
        trace_id = tracer.trace_id
        async with client.messages.stream(
            model=settings.anthropic_chat_model,
            max_tokens=2048,
            system=system,
            messages=messages,
            tools=[_CITATION_TOOL],
        ) as stream:
            current_tool_input = ""
            current_tool_name = ""
            async for event in stream:
                etype = getattr(event, "type", None)
                if etype == "content_block_start":
                    block = getattr(event, "content_block", None)
                    if block and getattr(block, "type", None) == "tool_use":
                        current_tool_name = getattr(block, "name", "")
                        current_tool_input = ""
                elif etype == "content_block_delta":
                    delta = getattr(event, "delta", None)
                    if delta is None:
                        continue
                    dtype = getattr(delta, "type", None)
                    if dtype == "text_delta":
                        text = getattr(delta, "text", "")
                        if text:
                            yield {"type": "token", "delta": text}
                    elif dtype == "input_json_delta":
                        current_tool_input += getattr(delta, "partial_json", "")
                elif etype == "content_block_stop":
                    if current_tool_name == "cite" and current_tool_input:
                        try:
                            parsed = json.loads(current_tool_input)
                            if parsed.get("chunk_id") in valid_chunk_ids:
                                yield {"type": "citation", "data": parsed}
                            else:
                                log.warning("citation.invalid_chunk_id", chunk_id=parsed.get("chunk_id"))
                        except json.JSONDecodeError:
                            log.warning("citation.parse_error")
                        current_tool_input = ""
                        current_tool_name = ""

            final = await stream.get_final_message()
            tokens_in = final.usage.input_tokens
            tokens_out = final.usage.output_tokens
            tracer.update(
                input={"system": "<elided>", "messages": len(messages)},
                output={"tokens_in": tokens_in, "tokens_out": tokens_out},
                usage={"input": tokens_in, "output": tokens_out},
            )

    yield {"type": "usage", "tokens_in": tokens_in, "tokens_out": tokens_out, "trace_id": trace_id}
